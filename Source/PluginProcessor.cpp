#include "PluginProcessor.h"
#include "PluginEditor.h"
#include "BuiltInKit.h"
#include "Colours.h"

namespace
{
    const std::array<juce::AudioBuffer<float>, pt::kit::kNumBuiltIns>& builtInSounds()
    {
        static const auto sounds = []
        {
            std::array<juce::AudioBuffer<float>, pt::kit::kNumBuiltIns> a;
            for (int i = 0; i < pt::kit::kNumBuiltIns; ++i) a[(size_t) i] = pt::kit::render (i);
            return a;
        }();
        return sounds;
    }

    std::unique_ptr<pt::SampleData> makeBuiltIn (int sound)
    {
        auto s = std::make_unique<pt::SampleData>();
        sound = juce::jlimit (0, pt::kit::kNumBuiltIns - 1, sound);
        s->buffer = builtInSounds()[(size_t) sound];
        s->sampleRate = pt::kit::kRate;
        s->name = pt::kit::soundName (sound);
        s->builtIn = sound;
        return s;
    }
}

//==============================================================================
PIGTrackerAudioProcessor::PIGTrackerAudioProcessor()
    : AudioProcessor (BusesProperties().withOutput ("Output", juce::AudioChannelSet::stereo(), true)),
      params (*this, nullptr, "Params", createLayout())
{
    formats.registerBasicFormats();

    for (int l = 0; l < pt::kMaxLanes; ++l)
    {
        auto& ln = lanes[(size_t) l];
        ln.colour     = pt::colours::defaultLane (l);
        ln.midiNote   = pt::kit::defaultMidiNote (l);
        ln.chokeGroup = pt::kit::defaultChokeGroup (l);
        ln.sample     = makeBuiltIn (l % pt::kit::kNumSounds);
        ln.name       = ln.sample->name;

        pVol[(size_t) l] = params.getRawParameterValue (laneParamId (l, "vol"));
        pPan[(size_t) l] = params.getRawParameterValue (laneParamId (l, "pan"));
        pVel[(size_t) l] = params.getRawParameterValue (laneParamId (l, "vel"));
    }
    pSync   = params.getRawParameterValue ("sync");
    pPlay   = params.getRawParameterValue ("play");
    pBpm    = params.getRawParameterValue ("bpm");
    pMaster = params.getRawParameterValue ("master");

    makeDefaultSong();
}

juce::AudioProcessorValueTreeState::ParameterLayout PIGTrackerAudioProcessor::createLayout()
{
    using namespace juce;
    AudioProcessorValueTreeState::ParameterLayout layout;
    layout.add (std::make_unique<AudioParameterBool>  (ParameterID { "sync", 1 }, "Sync to host", true));
    layout.add (std::make_unique<AudioParameterBool>  (ParameterID { "play", 1 }, "Play (free mode)", false));
    layout.add (std::make_unique<AudioParameterFloat> (ParameterID { "bpm", 1 }, "BPM (free mode)",
                                                       NormalisableRange<float> (30.0f, 300.0f, 0.1f), 120.0f));
    layout.add (std::make_unique<AudioParameterFloat> (ParameterID { "master", 1 }, "Master volume",
                                                       NormalisableRange<float> (-48.0f, 6.0f, 0.1f), 0.0f,
                                                       AudioParameterFloatAttributes().withLabel ("dB")));
    for (int l = 0; l < pt::kMaxLanes; ++l)
    {
        const String n = "Lane " + String (l + 1) + " ";
        layout.add (std::make_unique<AudioParameterFloat> (ParameterID { laneParamId (l, "vol"), 1 }, n + "volume",
                                                           NormalisableRange<float> (-48.0f, 6.0f, 0.1f, 2.0f), 0.0f,
                                                           AudioParameterFloatAttributes().withLabel ("dB")));
        layout.add (std::make_unique<AudioParameterFloat> (ParameterID { laneParamId (l, "pan"), 1 }, n + "pan",
                                                           NormalisableRange<float> (-1.0f, 1.0f, 0.01f), 0.0f));
        layout.add (std::make_unique<AudioParameterFloat> (ParameterID { laneParamId (l, "vel"), 1 }, n + "velocity sensitivity",
                                                           NormalisableRange<float> (0.0f, 1.0f, 0.01f), 0.7f));
    }
    return layout;
}

void PIGTrackerAudioProcessor::makeDefaultSong()
{
    pt::Song s;
    auto& p = s.patterns[0];
    auto hit = [&p] (int row, int lane, int vol)
    {
        auto& c = p.at (row, lane);
        c.note = pt::kDefaultNote; c.instrument = (uint8_t) (lane + 1); c.volume = (int8_t) vol;
    };
    // A plain rock beat over 4 bars of 16ths, with a small fill at the end.
    for (int bar = 0; bar < 4; ++bar)
    {
        const int b = bar * 16;
        hit (b + 0, 0, 64); hit (b + 8, 0, 60);
        if (bar % 2 == 1) hit (b + 10, 0, 50);
        hit (b + 4, 1, 64); hit (b + 12, 1, 64);
        for (int r = 0; r < 16; r += 2) hit (b + r, 3, r % 4 == 0 ? 52 : 36);
    }
    hit (62, 1, 30); hit (63, 1, 42);
    songData = std::move (s);
}

//==============================================================================
void PIGTrackerAudioProcessor::prepareToPlay (double sampleRate, int)
{
    sampler.prepare (sampleRate);
    lastTick = std::numeric_limits<juce::int64>::min();
    lastEndTick = -1.0e9;
}

bool PIGTrackerAudioProcessor::isBusesLayoutSupported (const BusesLayout& layouts) const
{
    const auto& out = layouts.getMainOutputChannelSet();
    return out == juce::AudioChannelSet::stereo() || out == juce::AudioChannelSet::mono();
}

void PIGTrackerAudioProcessor::scheduleTicks (double startBeat, double bpm, int numSamples, double sr)
{
    const auto& p = songData.current();
    const int speed = juce::jmax (1, songData.speed);
    const double ticksPerBeat   = (double) p.rowsPerBeat * speed;
    const double startTick      = startBeat * ticksPerBeat;
    const double ticksPerSample = bpm / 60.0 / sr * ticksPerBeat;
    const double endTick        = startTick + numSamples * ticksPerSample;

    // Each tick plays on the sample frame nearest to it. Blocks normally join up
    // exactly; tiny rounding gaps must not double or drop a tick.
    auto frameOf = [&] (juce::int64 k) { return (int) std::lround (((double) k - startTick) / ticksPerSample); };
    const bool continuous = std::abs (startTick - lastEndTick) < 0.5;
    auto k = (juce::int64) std::ceil (startTick - 0.5 * ticksPerSample - 1.0e-9);
    if (continuous && k <= lastTick) k = lastTick + 1;

    for (; frameOf (k) < numSamples; ++k)
    {
        if (k < 0) continue;   // pre-roll before the song start
        const int offset = juce::jlimit (0, numSamples - 1, frameOf (k));
        const int row  = (int) ((k / speed) % p.rows);
        const int tick = (int) (k % speed);

        for (int l = 0; l < numActiveLanes && numTriggers < kMaxTriggers; ++l)
        {
            int vol = 0;
            if (pt::triggerAt (p.at (row, l), tick, speed, vol))
            {
                // The volume column is a plain volume, like IT (linear, 0..64).
                triggers[(size_t) numTriggers++] = { offset, l, (float) vol / 64.0f };
            }
        }
        lastTick = k;
    }
    lastEndTick = endTick;

    const auto rowNow = (juce::int64) std::floor (startTick / speed);
    playRow = rowNow >= 0 ? (int) (rowNow % p.rows) : -1;
}

void PIGTrackerAudioProcessor::processBlock (juce::AudioBuffer<float>& buffer, juce::MidiBuffer& midi)
{
    juce::ScopedNoDenormals noDenormals;
    buffer.clear();
    const int n = buffer.getNumSamples();
    const double sr = getSampleRate();
    if (n == 0 || sr <= 0.0) return;

    numTriggers = 0;

    // Incoming MIDI notes play lanes directly.
    for (const auto meta : midi)
    {
        const auto m = meta.getMessage();
        if (! m.isNoteOn()) continue;
        for (int l = 0; l < numActiveLanes && numTriggers < kMaxTriggers; ++l)
            if (lanes[(size_t) l].midiNote == m.getNoteNumber())
            {
                const float sens = pVel[(size_t) l]->load();
                triggers[(size_t) numTriggers++] = { juce::jlimit (0, n - 1, meta.samplePosition), l,
                                                     std::pow (m.getFloatVelocity(), 2.0f * sens) };
            }
    }
    midi.clear();   // MIDI out comes in Phase 3

    // Where are we in the music?
    double bpm = pBpm->load();
    bool running = false;
    double startBeat = 0.0;

    if (pSync->load() > 0.5f)
    {
        if (auto* ph = getPlayHead())
            if (auto pos = ph->getPosition())
            {
                if (auto b = pos->getBpm()) bpm = *b;
                if (pos->getIsPlaying())
                    if (auto ppq = pos->getPpqPosition()) { running = true; startBeat = *ppq; }
            }
    }
    else if (pPlay->load() > 0.5f)
    {
        running = true;
        startBeat = freeBeats;
        freeBeats += n * bpm / 60.0 / sr;
    }
    else
    {
        freeBeats = 0.0;
    }
    shownBpm = bpm;

    const juce::SpinLock::ScopedLockType sl (lock);

    if (running && bpm > 0.0)
        scheduleTicks (startBeat, bpm, n, sr);
    else
    {
        playRow = -1;
        lastTick = std::numeric_limits<juce::int64>::min();
        lastEndTick = -1.0e9;
    }

    // Sort triggers by time (few of them, so insertion sort).
    for (int i = 1; i < numTriggers; ++i)
        for (int j = i; j > 0 && triggers[(size_t) j].offset < triggers[(size_t) j - 1].offset; --j)
            std::swap (triggers[(size_t) j], triggers[(size_t) j - 1]);

    // Lane gains for this block: volume and balance-style pan (centre = unity).
    float gl[pt::kMaxLanes], gr[pt::kMaxLanes];
    const float master = juce::Decibels::decibelsToGain (pMaster->load(), -48.0f);
    for (int l = 0; l < pt::kMaxLanes; ++l)
    {
        const float g = master * juce::Decibels::decibelsToGain (pVol[(size_t) l]->load(), -48.0f);
        const float pan = pPan[(size_t) l]->load();
        gl[l] = g * juce::jmin (1.0f, 1.0f - pan);
        gr[l] = g * juce::jmin (1.0f, 1.0f + pan);
    }
    if (buffer.getNumChannels() == 1)
        for (int l = 0; l < pt::kMaxLanes; ++l) gl[l] = 0.5f * (gl[l] + gr[l]);

    int pos = 0;
    for (int i = 0; i < numTriggers; ++i)
    {
        const auto& t = triggers[(size_t) i];
        sampler.render (buffer, pos, t.offset - pos, gl, gr);
        pos = t.offset;
        sampler.trigger (lanes, t.lane, t.gain);
    }
    sampler.render (buffer, pos, n - pos, gl, gr);
}

//==============================================================================
void PIGTrackerAudioProcessor::editCell (int row, int laneIndex, const std::function<void (pt::Cell&)>& fn)
{
    if (row < 0 || row >= pt::kMaxRows || laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        fn (songData.current().at (row, laneIndex));
    }
    requantSource.reset();
}

void PIGTrackerAudioProcessor::setRowsPerBeat (int rpb)
{
    rpb = juce::jlimit (1, 64, rpb);
    const auto& cur = songData.current();
    if (rpb == cur.rowsPerBeat) return;

    if (! requantSource) requantSource = cur;
    auto np = std::make_unique<pt::Pattern> (rpb == requantSource->rowsPerBeat
                                                 ? *requantSource
                                                 : pt::Pattern::requantized (*requantSource, rpb, songData.speed));
    np->beatsPerBar = cur.beatsPerBar;

    const juce::SpinLock::ScopedLockType sl (lock);
    songData.current() = *np;
}

void PIGTrackerAudioProcessor::setBeatsPerBar (int bpb)
{
    bpb = juce::jlimit (1, 32, bpb);
    const juce::SpinLock::ScopedLockType sl (lock);
    songData.current().beatsPerBar = bpb;
}

void PIGTrackerAudioProcessor::setPatternRows (int rows)
{
    rows = juce::jlimit (1, pt::kMaxRows, rows);
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        songData.current().rows = rows;
    }
    requantSource.reset();
}

//==============================================================================
std::unique_ptr<pt::SampleData> PIGTrackerAudioProcessor::readSample (const juce::File& file)
{
    std::unique_ptr<juce::AudioFormatReader> reader (formats.createReaderFor (file));
    if (reader == nullptr || reader->lengthInSamples <= 0) return nullptr;

    const int len = (int) juce::jmin<juce::int64> (reader->lengthInSamples, (juce::int64) (reader->sampleRate * 30.0));
    const int ch  = juce::jlimit (1, 2, (int) reader->numChannels);
    auto s = std::make_unique<pt::SampleData>();
    s->buffer.setSize (ch, len);
    reader->read (&s->buffer, 0, len, 0, true, ch > 1);
    s->sampleRate = reader->sampleRate;
    s->name = file.getFileNameWithoutExtension();
    s->file = file;
    return s;
}

void PIGTrackerAudioProcessor::setLaneSample (int laneIndex, std::unique_ptr<pt::SampleData> s)
{
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        sampler.stopLane (laneIndex);
        lanes[(size_t) laneIndex].name = s->name;
        std::swap (lanes[(size_t) laneIndex].sample, s);
    }
    s.reset();   // old sample freed here, off the audio thread
    ++songVersion;
}

bool PIGTrackerAudioProcessor::loadLaneSample (int laneIndex, const juce::File& file)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return false;
    auto s = readSample (file);
    if (s == nullptr) return false;
    setLaneSample (laneIndex, std::move (s));
    return true;
}

void PIGTrackerAudioProcessor::useBuiltInSound (int laneIndex, int sound)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    setLaneSample (laneIndex, makeBuiltIn (sound));
}

juce::String PIGTrackerAudioProcessor::loadKitFolder (const juce::File& folder)
{
    auto files = folder.findChildFiles (juce::File::findFiles, true, "*.wav;*.aif;*.aiff;*.flac");
    if (files.isEmpty()) return "No audio files in " + folder.getFileName();

    auto tokens = [] (const juce::File& f)
    {
        juce::StringArray t;
        t.addTokens (f.getFileNameWithoutExtension().toLowerCase()
                         .retainCharacters ("abcdefghijklmnopqrstuvwxyz0123456789 _-."), " _-.", "");
        t.removeEmptyStrings();
        return t;
    };
    auto has = [] (const juce::StringArray& t, std::initializer_list<const char*> words)
    {
        for (auto* w : words)
            for (auto& tok : t)
                if (juce::String (w).length() <= 3 ? tok == w : tok.contains (w)) return true;
        return false;
    };

    using Rule = std::function<bool (const juce::StringArray&)>;
    const Rule rules[pt::kit::kNumSounds] = {
        [&] (auto& t) { return has (t, { "kick", "bd", "bassdrum" }); },
        [&] (auto& t) { return has (t, { "snare", "sd", "snr" }); },
        [&] (auto& t) { return has (t, { "clap", "cp" }); },
        [&] (auto& t) { return has (t, { "hat", "hh", "chh", "closed" }) && ! has (t, { "open", "ohh", "oh" }); },
        [&] (auto& t) { return has (t, { "ohh" }) || (has (t, { "hat", "hh" }) && has (t, { "open", "oh" })); },
        [&] (auto& t) { return has (t, { "tom" }) && has (t, { "low", "lo", "floor", "ft" }); },
        [&] (auto& t) { return has (t, { "tom" }) && has (t, { "high", "hi", "rack", "mid" }); },
        [&] (auto& t) { return has (t, { "crash", "cymbal", "cym" }); } };

    juce::StringArray loaded;
    juce::Array<juce::File> used;
    for (int l = 0; l < pt::kit::kNumSounds; ++l)
    {
        juce::File best;
        for (auto& f : files)
            if (! used.contains (f) && rules[l] (tokens (f))
                && (best == juce::File() || f.getFileName().length() < best.getFileName().length()))
                best = f;
        if (best == juce::File() && (l == 5 || l == 6))   // any tom will do
            for (auto& f : files)
                if (! used.contains (f) && has (tokens (f), { "tom" })) { best = f; break; }

        if (best != juce::File() && loadLaneSample (l, best)) { used.add (best); loaded.add (pt::kit::soundName (l)); }
    }
    if (loaded.isEmpty()) return "Found no drum names in " + folder.getFileName();
    return "Loaded " + loaded.joinIntoString (", ") + " from " + folder.getFileName();
}

//==============================================================================
void PIGTrackerAudioProcessor::getStateInformation (juce::MemoryBlock& destData)
{
    juce::ValueTree root ("PIGTrackerState");
    root.setProperty ("version", 1, nullptr);
    root.setProperty ("barsVisible", barsVisible, nullptr);
    root.appendChild (params.copyState(), nullptr);
    root.appendChild (songData.toValueTree(), nullptr);

    juce::ValueTree lt ("Lanes");
    lt.setProperty ("count", numActiveLanes, nullptr);
    for (int l = 0; l < pt::kMaxLanes; ++l)
    {
        const auto& ln = lanes[(size_t) l];
        juce::ValueTree t ("Lane");
        t.setProperty ("index", l, nullptr);
        t.setProperty ("colour", ln.colour.toString(), nullptr);
        t.setProperty ("midiNote", ln.midiNote, nullptr);
        t.setProperty ("choke", ln.chokeGroup, nullptr);
        if (ln.sample != nullptr)
        {
            t.setProperty ("file", ln.sample->file.getFullPathName(), nullptr);
            t.setProperty ("builtIn", ln.sample->builtIn, nullptr);
        }
        lt.appendChild (t, nullptr);
    }
    root.appendChild (lt, nullptr);

    if (auto xml = root.createXml())
        copyXmlToBinary (*xml, destData);
}

void PIGTrackerAudioProcessor::setStateInformation (const void* data, int sizeInBytes)
{
    auto xml = getXmlFromBinary (data, sizeInBytes);
    if (xml == nullptr) return;
    auto root = juce::ValueTree::fromXml (*xml);
    if (! root.hasType ("PIGTrackerState")) return;
    barsVisible = juce::jlimit (1, 16, (int) root.getProperty ("barsVisible", 4));

    if (auto p = root.getChildWithName (params.state.getType()); p.isValid())
        params.replaceState (p.createCopy());

    if (auto st = root.getChildWithName ("Song"); st.isValid())
    {
        auto newSong = pt::Song::fromValueTree (st);
        {
            const juce::SpinLock::ScopedLockType sl (lock);
            std::swap (songData, newSong);
        }
        requantSource.reset();
    }

    if (auto lt = root.getChildWithName ("Lanes"); lt.isValid())
    {
        numActiveLanes = juce::jlimit (1, pt::kMaxLanes, (int) lt.getProperty ("count", pt::kDefaultLanes));
        for (auto t : lt)
        {
            const int l = t.getProperty ("index", -1);
            if (l < 0 || l >= pt::kMaxLanes) continue;
            auto& ln = lanes[(size_t) l];
            ln.colour     = juce::Colour::fromString (t.getProperty ("colour", ln.colour.toString()).toString());
            ln.midiNote   = juce::jlimit (0, 127, (int) t.getProperty ("midiNote", ln.midiNote));
            ln.chokeGroup = juce::jlimit (0, 16, (int) t.getProperty ("choke", ln.chokeGroup));

            const juce::String path = t.getProperty ("file").toString();
            const int builtIn = t.getProperty ("builtIn", l % pt::kit::kNumSounds);
            if (path.isNotEmpty())
            {
                const juce::File f (path);
                if (! loadLaneSample (l, f))
                {
                    // Keep the path so the sample comes back if the file reappears.
                    auto s = makeBuiltIn (l % pt::kit::kNumSounds);
                    s->file = f;
                    s->builtIn = -1;
                    s->name = "missing: " + f.getFileNameWithoutExtension();
                    setLaneSample (l, std::move (s));
                }
            }
            else
            {
                useBuiltInSound (l, builtIn >= 0 ? builtIn : l % pt::kit::kNumSounds);
            }
        }
    }
    ++songVersion;
}

//==============================================================================
juce::AudioProcessorEditor* PIGTrackerAudioProcessor::createEditor()
{
    return new PIGTrackerAudioProcessorEditor (*this);
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter()
{
    return new PIGTrackerAudioProcessor();
}
