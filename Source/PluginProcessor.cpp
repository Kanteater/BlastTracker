#include "PluginProcessor.h"
#include "ItFile.h"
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
    : AudioProcessor (outputBuses()),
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
        for (int k = 0; k < pt::knobs::Count; ++k) pKnob[(size_t) l][(size_t) k] = params.getRawParameterValue (knobParamId (l, k));
    }
    pSync   = params.getRawParameterValue ("sync");
    pPlay   = params.getRawParameterValue ("play");
    pBpm    = params.getRawParameterValue ("bpm");
    pMaster = params.getRawParameterValue ("master");
    pSongMode = params.getRawParameterValue ("songMode");

    makeDefaultSong();
    maker.onDone = [this] (const pt::DrumMaker::Result& r) { drumMade (r); };

    // The standalone app has no host to follow, so start on our own clock.
    if (wrapperType == wrapperType_Standalone)
        if (auto* prm = params.getParameter ("sync")) prm->setValueNotifyingHost (0.0f);
}

// Main, and for a DAW a few more, so lanes can have tracks of their own. The standalone app only has the speakers.
juce::AudioProcessor::BusesProperties PIGTrackerAudioProcessor::outputBuses()
{
    auto b = BusesProperties().withOutput ("Output", juce::AudioChannelSet::stereo(), true);
    if (juce::PluginHostType::getPluginLoadedAs() != wrapperType_Standalone)
        for (int i = 1; i <= pt::kLaneOutputs; ++i)
            b = b.withOutput ("Out " + juce::String (i), juce::AudioChannelSet::stereo(), true);
    return b;
}

void PIGTrackerAudioProcessor::setLaneOutput (int lane, int output)
{
    if (lane < 0 || lane >= pt::kMaxLanes) return;
    const juce::SpinLock::ScopedLockType sl (lock);
    lanes[(size_t) lane].output = juce::jlimit (0, pt::kLaneOutputs, output);
}

void PIGTrackerAudioProcessor::separateOutputs (bool separate)
{
    for (int l = 0; l < pt::kMaxLanes; ++l) setLaneOutput (l, separate && l < numActiveLanes ? l % pt::kLaneOutputs + 1 : 0);
}

juce::AudioProcessorValueTreeState::ParameterLayout PIGTrackerAudioProcessor::createLayout()
{
    using namespace juce;
    AudioProcessorValueTreeState::ParameterLayout layout;
    layout.add (std::make_unique<AudioParameterBool>  (ParameterID { "sync", 1 }, "Sync to host", true));
    layout.add (std::make_unique<AudioParameterBool>  (ParameterID { "play", 1 }, "Play (free mode)", false));
    layout.add (std::make_unique<AudioParameterBool>  (ParameterID { "songMode", 1 }, "Song mode (play the order list)", false));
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

    // The drum knobs, after everything older projects know.
    for (int l = 0; l < pt::kMaxLanes; ++l)
        for (int k = 0; k < pt::knobs::Count; ++k)
        {
            const auto& d = pt::knobs::all()[(size_t) k];
            const String name = "Lane " + String (l + 1) + " " + String (d.name).toLowerCase();
            if (pt::knobs::isSwitch (k))
            {
                layout.add (std::make_unique<AudioParameterBool> (ParameterID { knobParamId (l, k), 1 }, name, d.normal > 0.5f));
                continue;
            }
            NormalisableRange<float> range (d.lo, d.hi, d.step);
            if (d.mid != 0) range.setSkewForCentre (d.mid);
            layout.add (std::make_unique<AudioParameterFloat> (ParameterID { knobParamId (l, k), 1 }, name, range, d.normal,
                                                               AudioParameterFloatAttributes()
                                                                   .withStringFromValueFunction ([k] (float v, int) { return pt::knobs::text (k, v); })
                                                                   .withValueFromStringFunction ([k] (const String& t) { return pt::knobs::value (k, t); })));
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
    history.reset (songData, editPattern);
}

//==============================================================================
void PIGTrackerAudioProcessor::prepareToPlay (double sampleRate, int)
{
    sampler.prepare (sampleRate);
    drums.prepare (sampleRate);
    lastWindowEnd = -1.0e9;
    lastEndBeat = -1.0e9;
}

bool PIGTrackerAudioProcessor::isBusesLayoutSupported (const BusesLayout& layouts) const
{
    const auto& out = layouts.getMainOutputChannelSet();
    if (out != juce::AudioChannelSet::stereo() && out != juce::AudioChannelSet::mono()) return false;
    for (int i = 1; i < layouts.outputBuses.size(); ++i)          // the others are stereo or off
        if (! layouts.outputBuses.getReference (i).isDisabled() && layouts.outputBuses.getReference (i) != juce::AudioChannelSet::stereo()) return false;
    return true;
}

// Which pattern is playing at this beat, and where does it start and end?
// Pattern mode loops the edited pattern; song mode walks the order list.
bool PIGTrackerAudioProcessor::locate (double beat, bool songMode, Segment& seg) const
{
    if (! songMode)
    {
        const auto& p = songData.patterns[(size_t) editPattern];
        const double len = p.lengthInBeats();
        seg = { &p, editPattern, -1, std::floor (beat / len) * len, 0.0 };
        seg.end = seg.start + len;
        return true;
    }

    const double total = songData.lengthInBeats();
    if (total <= 0.0) return false;
    double acc = std::floor (beat / total) * total;
    const int n = (int) songData.order.size();
    for (int i = 0; i < n; ++i)
    {
        const int pi = songData.clampPattern (songData.order[(size_t) i]);
        const auto& p = songData.patterns[(size_t) pi];
        const double len = p.lengthInBeats();
        if (beat < acc + len || i == n - 1)
        {
            seg = { &p, pi, i, acc, acc + len };
            return true;
        }
        acc += len;
    }
    return false;
}

void PIGTrackerAudioProcessor::addTrigger (int offset, int l, const pt::TickEvent& ev, uint64_t place)
{
    if (ev.kind == pt::TickEvent::None || numTriggers >= kMaxTriggers) return;
    pt::Trigger t { offset, l, 1.0f, 1.0f, pt::Trigger::Note, 100.0f, 0.0f, 0 };
    if (ev.kind == pt::TickEvent::Cut)      t.kind = pt::Trigger::Cut;
    else if (ev.kind == pt::TickEvent::Off) t.kind = pt::Trigger::Off;
    else
    {
        // The volume column is a plain volume, like IT (linear, 0..64).
        t.gain = (float) ev.vol / 64.0f;
        t.rate = std::pow (2.0f, (float) (ev.note - pt::kDefaultNote) / 12.0f);
        // For a drum it is how hard it's hit. What varies from hit to hit comes from the
        // hit's place in the song, so it's the same on every play.
        t.strength = 100.0f * t.gain;
        t.note = (float) (ev.note - pt::kDefaultNote);
        t.seed = pt::drum::Rng::mix (place * 0x9e3779b97f4a7c15ull + (uint64_t) l + 1);
    }
    triggers[(size_t) numTriggers++] = t;
}

void PIGTrackerAudioProcessor::scheduleNotes (double startBeat, double bpm, int numSamples, double sr, bool songMode)
{
    const int speed = juce::jmax (1, songData.speed);
    const double beatsPerSample = bpm / 60.0 / sr;

    // Each note plays on the sample frame nearest to it. Blocks normally join up exactly;
    // a block that carries on from the last one starts looking where that one stopped, so
    // tiny rounding gaps can't double or drop a note.
    const bool joined = std::abs (startBeat - lastEndBeat) <= 1.0e-3;
    const double winStart = joined ? lastWindowEnd : startBeat - 0.5 * beatsPerSample;
    const double winEnd   = startBeat + (numSamples - 0.5) * beatsPerSample;

    double b = juce::jmax (winStart, 0.0);   // nothing plays in pre-roll before the song start
    bool fromTop = false;                    // this stretch starts at the top of its pattern
    Segment seg {};
    while (b < winEnd && locate (b, songMode, seg))
    {
        const auto& p = *seg.pattern;
        const double from = fromTop ? -1.0e9 : b;
        const double t0 = fromTop ? 0.0 : (b - seg.start) * p.rowsPerBeat, t1 = (juce::jmin (seg.end, winEnd) - seg.start) * p.rowsPerBeat;
        // Its place: which time around, where in the order list, which pattern, which tick.
        const auto round = (uint64_t) std::llround (std::floor (seg.start / (songMode ? songData.lengthInBeats() : p.lengthInBeats()) + 1.0e-6));
        const uint64_t place = pt::drum::Rng::mix ((round << 32) ^ ((uint64_t) (seg.orderIndex + 1) << 20) ^ (uint64_t) seg.patternIndex);

        // A row's notes lie at most half a row before it and two rows after it.
        const int first = juce::jmax (0, (int) std::floor (t0) - 2), last = juce::jmin (p.rows - 1, (int) std::floor (t1) + 1);
        for (int row = first; row <= last; ++row)
            for (int l = 0; l < numActiveLanes; ++l)
                pt::eventsOfRow (p, row, l, speed, t0 - 1.0e-6, t1 + 1.0e-6, [&] (double time, const pt::TickEvent& ev, int tick, int extra)
                {
                    const double beat = seg.start + time / p.rowsPerBeat;
                    if (beat < from || beat >= winEnd || beat >= seg.end - 1.0e-9) return;
                    const int offset = juce::jlimit (0, numSamples - 1, (int) std::lround ((beat - startBeat) / beatsPerSample));
                    addTrigger (offset, l, ev, place + (uint64_t) (row * speed + tick) + ((uint64_t) extra << 40));
                });
        const double end = seg.end;
        b = end + 1.0e-9;
        fromTop = true;
        if (end >= winEnd) break;
    }
    lastWindowEnd = winEnd;
    lastEndBeat = startBeat + numSamples * beatsPerSample;

    if (startBeat >= 0.0 && locate (startBeat, songMode, seg))
    {
        playRow     = juce::jlimit (0, seg.pattern->rows - 1, (int) std::floor ((startBeat - seg.start) * seg.pattern->rowsPerBeat));
        playTime    = juce::jlimit (0.0, (double) seg.pattern->rows, (startBeat - seg.start) * seg.pattern->rowsPerBeat);
        playOrder   = seg.orderIndex;
        playPattern = seg.patternIndex;
    }
    else
    {
        playRow = -1; playTime = -1.0; playOrder = -1; playPattern = -1;
    }
}

void PIGTrackerAudioProcessor::processBlock (juce::AudioBuffer<float>& buffer, juce::MidiBuffer& midi)
{
    juce::ScopedNoDenormals noDenormals;
    buffer.clear();
    const int n = buffer.getNumSamples();
    const double sr = getSampleRate();
    if (n == 0 || sr <= 0.0) return;

    numTriggers = 0;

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
        if (const double s = pendingStartBeat.exchange (-1.0); s >= 0.0) freeBeats = s;
        running = true;
        startBeat = freeBeats;
        resumeBeat = freeBeats;
        freeBeats += n * bpm / 60.0 / sr;
    }
    else
    {
        freeBeats = 0.0;
    }
    shownBpm = bpm;

    // Incoming MIDI notes play lanes directly.
    for (const auto meta : midi)
    {
        const auto m = meta.getMessage();
        if (! m.isNoteOn()) continue;
        for (int l = 0; l < numActiveLanes && numTriggers < kMaxTriggers; ++l)
            if (lanes[(size_t) l].midiNote == m.getNoteNumber())
            {
                const float sens = pVel[(size_t) l]->load();
                const float v = m.getFloatVelocity();
                // A note's place in the song, to the nearest 1/48 beat, decides how the hit varies.
                const uint64_t place = running ? (uint64_t) std::llround ((startBeat + meta.samplePosition * bpm / 60.0 / sr) * 48.0) + (1ull << 40)
                                               : ++handHits + (1ull << 41);
                triggers[(size_t) numTriggers++] = { juce::jlimit (0, n - 1, meta.samplePosition), l,
                                                     std::pow (v, 2.0f * sens), 1.0f, pt::Trigger::Note,
                                                     100.0f * std::pow (v, sens / 0.7f), 0.0f,
                                                     pt::drum::Rng::mix (place * 0x9e3779b97f4a7c15ull + (uint64_t) l + 1) };
            }
    }
    midi.clear();   // MIDI out comes in Phase 3

    const juce::SpinLock::ScopedLockType sl (lock);

    for (int i = 0; i < numPreviews && numTriggers < kMaxTriggers; ++i)
    {
        pt::TickEvent ev; ev.kind = pt::TickEvent::Note; ev.note = previews[(size_t) i].note; ev.vol = previews[(size_t) i].vol;
        addTrigger (0, previews[(size_t) i].lane, ev, ++handHits + (1ull << 41));
    }
    numPreviews = 0;

    if (running && bpm > 0.0)
        scheduleNotes (startBeat, bpm, n, sr, pSongMode->load() > 0.5f);
    else
    {
        playRow = -1; playTime = -1.0; playOrder = -1; playPattern = -1;
        lastWindowEnd = -1.0e9;
        lastEndBeat = -1.0e9;
    }

    // Sort triggers by time (few of them, so insertion sort).
    for (int i = 1; i < numTriggers; ++i)
        for (int j = i; j > 0 && triggers[(size_t) j].offset < triggers[(size_t) j - 1].offset; --j)
            std::swap (triggers[(size_t) j], triggers[(size_t) j - 1]);

    // Where each lane goes, with its volume and balance-style pan (centre = unity). An output the host has switched off, or doesn't have, becomes Main, so no lane goes missing.
    pt::LaneOut outs[pt::kMaxLanes];
    auto channelsOf = [&] (int bus, pt::LaneOut& o)
    {
        const auto* b = getBus (false, bus);
        if (b == nullptr || ! b->isEnabled()) return false;
        const int first = getChannelIndexInProcessBlockBuffer (false, bus, 0), count = b->getNumberOfChannels();
        if (count < 1 || first < 0 || first + count > buffer.getNumChannels()) return false;
        o.L = buffer.getWritePointer (first);
        o.R = count > 1 ? buffer.getWritePointer (first + 1) : nullptr;
        return true;
    };
    pt::LaneOut mainOut;
    if (! channelsOf (0, mainOut))
    {
        if (buffer.getNumChannels() == 0) return;
        mainOut.L = buffer.getWritePointer (0);
        mainOut.R = buffer.getNumChannels() > 1 ? buffer.getWritePointer (1) : nullptr;
    }
    const float master = juce::Decibels::decibelsToGain (pMaster->load(), -48.0f);
    for (int l = 0; l < pt::kMaxLanes; ++l)
    {
        const float g = master * juce::Decibels::decibelsToGain (pVol[(size_t) l]->load(), -48.0f);
        const float pan = pPan[(size_t) l]->load();
        auto& o = outs[l];
        if (const int own = lanes[(size_t) l].output; own == 0 || ! channelsOf (own, o)) o = mainOut;
        o.gl = g * juce::jmin (1.0f, 1.0f - pan);
        o.gr = g * juce::jmin (1.0f, 1.0f + pan);
        if (o.R == nullptr) o.gl = 0.5f * (o.gl + o.gr);
    }

    int pos = 0;
    auto renderTo = [&] (int end)
    {
        if (end <= pos) return;
        sampler.render (outs, pos, end - pos);
        drums.render (outs, pos, end - pos);
        pos = end;
    };
    for (int i = 0; i < numTriggers; ++i)
    {
        const auto& t = triggers[(size_t) i];
        renderTo (t.offset);
        playTrigger (t);
    }
    renderTo (n);
}

void PIGTrackerAudioProcessor::playTrigger (const pt::Trigger& t)
{
    const auto& ln = lanes[(size_t) t.lane];
    if (t.kind != pt::Trigger::Note)
    {
        const double fade = t.kind == pt::Trigger::Cut ? 0.003 : 0.05;
        sampler.releaseLane (t.lane, fade);
        drums.releaseLane (t.lane, fade);
        return;
    }

    if (ln.chokeGroup > 0)          // the sampler does this for its own voices
        for (int l = 0; l < numActiveLanes; ++l)
            if (l != t.lane && lanes[(size_t) l].chokeGroup == ln.chokeGroup)
            {
                drums.releaseLane (l, 0.006);
                if (ln.playingDrum() != nullptr) sampler.releaseLane (l, 0.006);
            }

    if (ln.playingDrum() == nullptr) { sampler.trigger (lanes, t.lane, t.gain, t.rate); return; }
    if (t.strength <= 0.0f) return;
    const auto s = pt::knobs::toEngine ([this, &t] (int k) { return pKnob[(size_t) t.lane][(size_t) k]->load (std::memory_order_relaxed); });
    drums.trigger (t.lane, ln.drum->recipe, s.k, t.strength, t.note, t.seed, s.strikes, s.spread, s.overlap, s.flat);
}

//==============================================================================
// Every change to a pattern goes through here: it is made on a copy, which then takes
// the pattern's place, so the audio thread never waits for it.
void PIGTrackerAudioProcessor::changePattern (const std::function<void (pt::Pattern&)>& fn)
{
    auto next = std::make_unique<pt::Pattern> (pattern());
    fn (*next);
    if (*next == pattern()) return;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        std::swap (songData.patterns[(size_t) editPattern], *next);
    }
    requantSource.reset();
    history.changed (songData, editPattern);
}

void PIGTrackerAudioProcessor::editCell (int row, int laneIndex, const std::function<void (pt::Cell&)>& fn)
{
    if (row < 0 || row >= pt::kMaxRows || laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    changePattern ([&] (pt::Pattern& p) { fn (p.at (row, laneIndex)); p.tidy (row, laneIndex); });
}

void PIGTrackerAudioProcessor::insertRow (int row, int laneIndex)
{
    if (row < 0 || laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    changePattern ([&] (pt::Pattern& p) { p.insertRow (row, laneIndex, songData.speed); });
}

void PIGTrackerAudioProcessor::deleteRow (int row, int laneIndex)
{
    if (row < 0 || laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    changePattern ([&] (pt::Pattern& p) { p.deleteRow (row, laneIndex, songData.speed); });
}

void PIGTrackerAudioProcessor::showSong (pt::Song&& s, int patternIndex)
{
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        std::swap (songData, s);
        editPattern = songData.clampPattern (patternIndex);
    }
    requantSource.reset();
}

bool PIGTrackerAudioProcessor::undo()
{
    if (! history.canUndo()) return false;
    const int show = history.undo();
    showSong (history.song(), show);
    return true;
}

bool PIGTrackerAudioProcessor::redo()
{
    if (! history.canRedo()) return false;
    const int show = history.redo();
    showSong (history.song(), show);
    return true;
}

void PIGTrackerAudioProcessor::previewNote (int laneIndex, int note, int vol)
{
    const juce::SpinLock::ScopedLockType sl (lock);
    if (numPreviews < (int) previews.size())
        previews[(size_t) numPreviews++] = { laneIndex, note, vol };
}

void PIGTrackerAudioProcessor::startFreeAt (double beat, bool songMode)
{
    auto set = [this] (const char* id, float v)
    {
        if (auto* prm = params.getParameter (id)) prm->setValueNotifyingHost (prm->convertTo0to1 (v));
    };
    if (pSync->load() > 0.5f)
    {
        set ("bpm", (float) shownBpm.load());   // carry on at the host's tempo
        set ("sync", 0.0f);
    }
    set ("songMode", songMode ? 1.0f : 0.0f);
    pendingStartBeat = beat;                  // picked up by the audio thread with the play flag
    set ("play", 1.0f);
}

void PIGTrackerAudioProcessor::playSongFromTop()
{
    startFreeAt (0.0, true);
}

// The start of the row it stopped on, so that row's hits aren't cut into.
double PIGTrackerAudioProcessor::resumePoint (int& row) const
{
    Segment seg {};
    const double beat = resumeBeat.load();
    row = 0;
    if (beat <= 0.0 || ! locate (beat, pSongMode->load() > 0.5f, seg)) return 0.0;
    row = juce::jlimit (0, seg.pattern->rows - 1, (int) std::floor ((beat - seg.start) * seg.pattern->rowsPerBeat + 1.0e-6));
    return seg.start + row / (double) seg.pattern->rowsPerBeat;
}

int PIGTrackerAudioProcessor::resumeRow() const { int row; resumePoint (row); return row; }

void PIGTrackerAudioProcessor::resumePlayback()
{
    int row;
    startFreeAt (resumePoint (row), pSongMode->load() > 0.5f);
}

void PIGTrackerAudioProcessor::playPatternFrom (int row)
{
    const auto& p = pattern();
    startFreeAt (juce::jlimit (0, p.rows - 1, row) / (double) p.rowsPerBeat, false);
}

void PIGTrackerAudioProcessor::playFromRow (int row)
{
    if (pSongMode->load() < 0.5f) { playPatternFrom (row); return; }

    // Find where the edit pattern sits in the order list (first place it appears).
    double beat = 0.0;
    for (int o : songData.order)
    {
        if (songData.clampPattern (o) == editPattern)
        {
            const auto& p = pattern();
            startFreeAt (beat + juce::jlimit (0, p.rows - 1, row) / (double) p.rowsPerBeat, true);
            return;
        }
        beat += songData.patterns[(size_t) songData.clampPattern (o)].lengthInBeats();
    }
    playPatternFrom (row);   // not in the order list: just loop it
}

void PIGTrackerAudioProcessor::stopPlayback()
{
    if (auto* prm = params.getParameter ("play")) prm->setValueNotifyingHost (0.0f);
}

void PIGTrackerAudioProcessor::setRowsPerBeat (int rpb)
{
    rpb = juce::jlimit (1, 64, rpb);
    const auto& cur = pattern();
    if (rpb == cur.rowsPerBeat) return;

    if (! requantSource) requantSource = cur;
    auto np = std::make_unique<pt::Pattern> (rpb == requantSource->rowsPerBeat
                                                 ? *requantSource
                                                 : pt::Pattern::requantized (*requantSource, rpb, songData.speed));
    np->beatsPerBar = cur.beatsPerBar;

    auto source = std::move (requantSource);
    changePattern ([&np] (pt::Pattern& p) { std::swap (p, *np); });
    requantSource = std::move (source);
}

void PIGTrackerAudioProcessor::setBeatsPerBar (int bpb)
{
    bpb = juce::jlimit (1, 32, bpb);
    auto source = std::move (requantSource);
    changePattern ([bpb] (pt::Pattern& p) { p.beatsPerBar = bpb; });
    requantSource = std::move (source);
}

void PIGTrackerAudioProcessor::setPatternRows (int rows)
{
    rows = juce::jlimit (1, pt::kMaxRows, rows);
    changePattern ([this, rows] (pt::Pattern& p) { p.rows = rows; p.tidyRows (songData.speed); });
}

//==============================================================================
void PIGTrackerAudioProcessor::setEditPattern (int index)
{
    index = songData.clampPattern (index);
    if (index == editPattern) return;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        editPattern = index;
    }
    requantSource.reset();
}

int PIGTrackerAudioProcessor::newPattern()
{
    if ((int) songData.patterns.size() >= pt::kMaxPatterns) return editPattern;
    pt::Pattern p;
    p.rows = pattern().rows;
    p.rowsPerBeat = pattern().rowsPerBeat;
    p.beatsPerBar = pattern().beatsPerBar;
    {
        const juce::SpinLock::ScopedLockType sl (lock);   // capacity is reserved, so no reallocation here
        songData.patterns.push_back (p);
    }
    setEditPattern ((int) songData.patterns.size() - 1);
    history.changed (songData, editPattern);
    return editPattern;
}

int PIGTrackerAudioProcessor::clonePattern()
{
    if ((int) songData.patterns.size() >= pt::kMaxPatterns) return editPattern;
    pt::Pattern copy = pattern();
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        songData.patterns.push_back (std::move (copy));
    }
    setEditPattern ((int) songData.patterns.size() - 1);
    history.changed (songData, editPattern);
    return editPattern;
}

void PIGTrackerAudioProcessor::setOrderPattern (int orderIndex, int patternIndex)
{
    if (orderIndex < 0 || orderIndex >= (int) songData.order.size()) return;
    patternIndex = songData.clampPattern (patternIndex);
    if (songData.order[(size_t) orderIndex] == patternIndex) return;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        songData.order[(size_t) orderIndex] = patternIndex;
    }
    history.changed (songData, -1);
}

void PIGTrackerAudioProcessor::insertOrder (int orderIndex)
{
    auto order = songData.order;   // build the new list off the audio thread's lock
    if ((int) order.size() >= pt::kMaxOrders) return;
    orderIndex = juce::jlimit (0, (int) order.size(), orderIndex);
    const int value = order.empty() ? editPattern : order[(size_t) juce::jmin (orderIndex, (int) order.size() - 1)];
    order.insert (order.begin() + orderIndex, value);
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        std::swap (songData.order, order);
    }
    history.changed (songData, -1);
}

void PIGTrackerAudioProcessor::deleteOrder (int orderIndex)
{
    auto order = songData.order;
    if (order.size() <= 1 || orderIndex < 0 || orderIndex >= (int) order.size()) return;
    order.erase (order.begin() + orderIndex);
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        std::swap (songData.order, order);
    }
    history.changed (songData, -1);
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

namespace
{
    pt::it::Result readTrackerFile (const juce::File& file)
    {
        pt::it::Result r;
        juce::MemoryBlock mb;
        if (file.getSize() > 256 * 1024 * 1024) r.error = "This file is too big for a tracker file";
        else if (! file.loadFileAsData (mb))    r.error = "Couldn't read " + file.getFileName().toStdString();
        else r = pt::it::read (static_cast<const uint8_t*> (mb.getData()), mb.getSize());
        return r;
    }
    juce::String nameOf (const pt::it::Sample& s, int number)
    {
        const auto n = juce::String::fromUTF8 (s.name.c_str()).trim(), f = juce::String::fromUTF8 (s.fileName.c_str()).trim();
        return n.isNotEmpty() ? n : f.isNotEmpty() ? f : "Sample " + juce::String (number);
    }
}

std::vector<PIGTrackerAudioProcessor::TrackerSample> PIGTrackerAudioProcessor::trackerSamples (const juce::File& file, juce::String& error)
{
    std::vector<TrackerSample> v;
    const auto r = readTrackerFile (file);
    error = juce::String::fromUTF8 (r.error.c_str());
    if (! r.ok()) return v;
    const auto use = pt::it::usage (r.song);
    for (size_t i = 0; i < r.song.samples.size(); ++i)
    {
        const auto& s = r.song.samples[i];
        if (! s.hasAudio() && s.problem.empty()) continue;        // an empty slot, often just a line of the song's message
        const double rate = i < use.size() ? use[i].rate : (double) s.rate;
        v.push_back ({ (int) i + 1, nameOf (s, (int) i + 1), rate, rate > 0 ? s.frames() / rate : 0.0, i < use.size() ? use[i].hits : 0,
                       s.hasAudio() ? juce::String() : juce::String::fromUTF8 (s.problem.c_str()) });
    }
    if (v.empty()) error = "There are no samples in " + file.getFileName();
    return v;
}

std::unique_ptr<pt::SampleData> PIGTrackerAudioProcessor::readTrackerSample (const juce::File& file, int number)
{
    const auto r = readTrackerFile (file);
    if (! r.ok() || number < 1 || number > (int) r.song.samples.size()) return nullptr;
    const auto& x = r.song.samples[(size_t) number - 1];
    if (! x.hasAudio()) return nullptr;
    const auto use = pt::it::usage (r.song);
    const double rate = use[(size_t) number - 1].rate;
    if (! (rate > 0)) return nullptr;

    const int ch = juce::jlimit (1, 2, (int) x.audio.size()), len = (int) juce::jmin ((double) x.frames(), rate * 30.0);
    if (len < 1) return nullptr;
    auto s = std::make_unique<pt::SampleData>();
    s->buffer.setSize (ch, len);
    for (int c = 0; c < ch; ++c) s->buffer.copyFrom (c, 0, x.audio[(size_t) c].data(), len);
    s->sampleRate = rate;
    s->name = nameOf (x, number);
    s->file = file;
    s->number = number;
    return s;
}

bool PIGTrackerAudioProcessor::loadLaneTrackerSample (int laneIndex, const juce::File& file, int number)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return false;
    auto s = readTrackerSample (file, number);
    if (s == nullptr) return false;
    setLaneSample (laneIndex, std::move (s));
    return true;
}

void PIGTrackerAudioProcessor::setLaneSample (int laneIndex, std::unique_ptr<pt::SampleData> s)
{
    std::unique_ptr<pt::DrumData> oldDrum;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        sampler.stopLane (laneIndex);
        lanes[(size_t) laneIndex].name = s->name;
        std::swap (lanes[(size_t) laneIndex].sample, s);
        std::swap (lanes[(size_t) laneIndex].drum, oldDrum);
        lanes[(size_t) laneIndex].playSample = false;
        ++lanes[(size_t) laneIndex].sampleTicket;
    }
    s.reset();   // old sample freed here, off the audio thread
    oldDrum.reset();
    softSamples[(size_t) laneIndex].reset();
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

//==============================================================================
void PIGTrackerAudioProcessor::setLaneDrum (int laneIndex, std::unique_ptr<pt::DrumData> d, bool useItsSettings)
{
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        sampler.stopLane (laneIndex);
        lanes[(size_t) laneIndex].name = d->name;
        std::swap (lanes[(size_t) laneIndex].drum, d);
        lanes[(size_t) laneIndex].playSample = false;
    }
    d.reset();   // the old one is freed here; hits still ringing don't need it
    if (useItsSettings) resetLaneDrum (laneIndex);
    ++songVersion;
}

void PIGTrackerAudioProcessor::resetLaneDrum (int laneIndex)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes || lanes[(size_t) laneIndex].drum == nullptr) return;
    const auto start = lanes[(size_t) laneIndex].drum->start;
    for (int k = 0; k < pt::knobs::Count; ++k)
        if (auto* prm = params.getParameter (knobParamId (laneIndex, k)))
        {
            const auto& def = pt::knobs::all()[(size_t) k];
            const auto* v = start.getVarPointer (def.id);
            const float want = juce::jlimit (def.lo, def.hi, v != nullptr ? (float) *v : def.normal);
            if (const float n = prm->convertTo0to1 (want); std::abs (n - prm->getValue()) > 1.0e-6f) prm->setValueNotifyingHost (n);
        }
}

bool PIGTrackerAudioProcessor::loadLaneDrum (int laneIndex, const juce::File& file)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return false;
    auto d = pt::drumfile::read (file);
    if (d == nullptr) return false;
    setLaneDrum (laneIndex, std::move (d), true);
    return true;
}

juce::File PIGTrackerAudioProcessor::laneDrumFile (int laneIndex) const
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes || lanes[(size_t) laneIndex].drum == nullptr) return {};
    return pt::drumfile::find (lanes[(size_t) laneIndex].drum->file);
}

juce::String PIGTrackerAudioProcessor::moveLaneDrum (int laneIndex, const juce::File& folder)
{
    const auto from = laneDrumFile (laneIndex);
    if (! from.existsAsFile()) return "This drum only lives in the project. Save it first";
    if (from.getParentDirectory() == folder) return {};
    const auto to = folder.getChildFile (from.getFileName());
    if (to.exists()) return "There is already a " + from.getFileNameWithoutExtension() + " in " + folder.getFileName();          // moveFileTo would replace it
    if (! folder.createDirectory() || ! from.moveFileTo (to)) return "Couldn't move " + from.getFileName();
    for (auto& l : lanes) if (l.drum != nullptr && l.drum->file.getFileName() == from.getFileName() && ! l.drum->file.existsAsFile()) l.drum->file = to;
    return {};
}

bool PIGTrackerAudioProcessor::stepLaneDrum (int laneIndex, int direction)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return false;
    const auto now = laneDrumFile (laneIndex);
    auto files = pt::drumfile::in (now.existsAsFile() ? now.getParentDirectory() : pt::drumfile::folder());
    if (files.isEmpty()) files = pt::drumfile::all (pt::drumfile::folder());          // all of them are in folders
    if (files.isEmpty()) return false;
    const int i = files.indexOf (now), n = files.size();
    return loadLaneDrum (laneIndex, files[i < 0 ? (direction > 0 ? 0 : n - 1) : (i + direction + n) % n]);
}

bool PIGTrackerAudioProcessor::saveLaneDrum (int laneIndex, const juce::File& file)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes || lanes[(size_t) laneIndex].drum == nullptr) return false;
    juce::NamedValueSet now;
    for (int k = 0; k < pt::knobs::Count; ++k)
        if (const float v = pKnob[(size_t) laneIndex][(size_t) k]->load(); std::abs (v - pt::knobs::all()[(size_t) k].normal) > 1.0e-4f)
            now.set (pt::knobs::all()[(size_t) k].id, v);
    const auto text = pt::drumfile::withSettings (*lanes[(size_t) laneIndex].drum, file.getFileNameWithoutExtension(), now);
    file.getParentDirectory().createDirectory();
    return file.replaceWithText (text) && loadLaneDrum (laneIndex, file);
}

void PIGTrackerAudioProcessor::compareLane (int laneIndex, bool playSample)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return;
    auto& ln = lanes[(size_t) laneIndex];
    if (ln.drum == nullptr || ln.sample == nullptr || ln.playSample == playSample) return;
    {
        const juce::SpinLock::ScopedLockType sl (lock);
        sampler.releaseLane (laneIndex, 0.003);
        drums.releaseLane (laneIndex, 0.003);
        ln.playSample = playSample;
        ln.name = playSample ? ln.sample->name : ln.drum->name;
    }
    ++songVersion;
}

bool PIGTrackerAudioProcessor::setSoftSample (int laneIndex, const juce::File& file, int number)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes) return false;
    auto s = number > 0 ? readTrackerSample (file, number) : readSample (file);
    if (s == nullptr) return false;
    softSamples[(size_t) laneIndex] = std::move (s);
    return true;
}

void PIGTrackerAudioProcessor::clearSoftSample (int laneIndex)
{
    if (laneIndex >= 0 && laneIndex < pt::kMaxLanes) softSamples[(size_t) laneIndex].reset();
}

int PIGTrackerAudioProcessor::likelySoftStrength (int laneIndex, int strength) const
{
    auto level = [] (const pt::SampleData* s)          // dB, over the .4 s after its peak
    {
        if (s == nullptr || s->buffer.getNumSamples() == 0) return 0.0;
        const auto& b = s->buffer; int peak = 0; float most = -1; double e = 0;
        for (int i = 0; i < b.getNumSamples(); ++i) if (const float a = std::abs (b.getSample (0, i)); a > most) { most = a; peak = i; }
        const int n = juce::jmax (1, (int) (.4 * s->sampleRate));
        for (int i = peak; i < juce::jmin (peak + n, b.getNumSamples()); ++i) e += juce::square ((double) b.getSample (0, i));
        return 10.0 * std::log10 (e / n + 1.0e-14);
    };
    const double quieter = level (lanes[(size_t) laneIndex].sample.get()) - level (softSamples[(size_t) laneIndex].get());
    if (quieter < 3) return juce::jmin (20, strength - 5);          // evened out by whoever recorded it: can't tell
    return juce::jlimit (0, strength - 5, 5 * juce::roundToInt ((strength - quieter / .21) / 5.0));          // 0 to 100 % is 21 dB
}

juce::String PIGTrackerAudioProcessor::makeLaneDrum (int laneIndex, int kind, int strength, int softStrength)
{
    if (laneIndex < 0 || laneIndex >= pt::kMaxLanes || lanes[(size_t) laneIndex].sample == nullptr) return "There is no sample on this lane";
    const auto& ln = lanes[(size_t) laneIndex];
    return maker.make (laneIndex, ln.sampleTicket, *ln.sample, kind, strength, softSamples[(size_t) laneIndex].get(), softStrength);
}

// The maker is done. If the lane has another sample by now, the drum only waits in the folder.
void PIGTrackerAudioProcessor::drumMade (const pt::DrumMaker::Result& r)
{
    const auto name = r.drum.getFileNameWithoutExtension();
    const bool wanted = lanes[(size_t) r.lane].sampleTicket == r.ticket && loadLaneDrum (r.lane, r.drum);
    if (onMakerMessage)
        onMakerMessage (name + (wanted ? " is ready on lane " + juce::String (r.lane + 1) : juce::String (" is ready in your drums"))
                        + (r.note.isNotEmpty() ? " (" + r.note + ")" : juce::String()));
}

void PIGTrackerAudioProcessor::hitLane (int laneIndex, int vol) { previewNote (laneIndex, pt::kDefaultNote, vol); }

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
    root.setProperty ("viewMode", viewMode, nullptr);
    root.setProperty ("rollPitch", rollPitch, nullptr);
    root.setProperty ("rollSnap", rollSnap, nullptr);
    root.setProperty ("rollBars", rollBars, nullptr);
    root.setProperty ("octave", octave, nullptr);
    root.setProperty ("editStep", editStep, nullptr);
    root.setProperty ("trackerColumns", trackerColumns, nullptr);
    root.setProperty ("editPattern", editPattern, nullptr);
    root.setProperty ("selectedLane", selectedLane, nullptr);
    root.setProperty ("panelOpen", panelOpen, nullptr);
    root.setProperty ("panelMore", panelMore, nullptr);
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
        t.setProperty ("output", ln.output, nullptr);
        if (ln.sample != nullptr)
        {
            t.setProperty ("file", ln.sample->file.getFullPathName(), nullptr);
            t.setProperty ("builtIn", ln.sample->builtIn, nullptr);
            if (ln.sample->number > 0) t.setProperty ("sampleNumber", ln.sample->number, nullptr);
        }
        if (ln.drum != nullptr)          // the whole drum goes into the project, so it doesn't need the file
        {
            t.setProperty ("drum", ln.drum->text, nullptr);
            t.setProperty ("drumFile", ln.drum->file.getFullPathName(), nullptr);
            t.setProperty ("drumName", ln.drum->name, nullptr);
            t.setProperty ("playSample", ln.playSample, nullptr);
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
    viewMode    = juce::jlimit (0, 2, (int) root.getProperty ("viewMode", 0));
    rollPitch   = root.getProperty ("rollPitch", false);
    rollSnap    = root.getProperty ("rollSnap", true);
    rollBars    = juce::jlimit (1, 16, (int) root.getProperty ("rollBars", 2));
    octave      = juce::jlimit (0, 9, (int) root.getProperty ("octave", 5));
    editStep    = juce::jlimit (0, 16, (int) root.getProperty ("editStep", 1));
    trackerColumns = juce::jlimit (0, 3, (int) root.getProperty ("trackerColumns", 3));

    selectedLane   = juce::jlimit (0, pt::kDefaultLanes - 1, (int) root.getProperty ("selectedLane", 0));
    panelOpen      = root.getProperty ("panelOpen", true);
    panelMore      = root.getProperty ("panelMore", false);

    if (auto p = root.getChildWithName (params.state.getType()); p.isValid())
        params.replaceState (p.createCopy());

    if (auto st = root.getChildWithName ("Song"); st.isValid())
    {
        auto newSong = pt::Song::fromValueTree (st);
        {
            const juce::SpinLock::ScopedLockType sl (lock);
            std::swap (songData, newSong);
            editPattern = songData.clampPattern ((int) root.getProperty ("editPattern", 0));
        }
        requantSource.reset();
        history.reset (songData, editPattern);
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
            setLaneOutput (l, (int) t.getProperty ("output", 0));

            const juce::String path = t.getProperty ("file").toString();
            const int builtIn = t.getProperty ("builtIn", l % pt::kit::kNumSounds);
            if (path.isNotEmpty())
            {
                const juce::File f (path);
                const int number = t.getProperty ("sampleNumber", 0);
                if (! (number > 0 ? loadLaneTrackerSample (l, f, number) : loadLaneSample (l, f)))
                {
                    // Keep the path so the sample comes back if the file reappears.
                    auto s = makeBuiltIn (l % pt::kit::kNumSounds);
                    s->file = f;
                    s->number = number;
                    s->builtIn = -1;
                    s->name = "missing: " + f.getFileNameWithoutExtension();
                    setLaneSample (l, std::move (s));
                }
            }
            else
            {
                useBuiltInSound (l, builtIn >= 0 ? builtIn : l % pt::kit::kNumSounds);
            }
            if (const auto text = t.getProperty ("drum").toString(); text.isNotEmpty())
                if (auto d = pt::drumfile::read (text, juce::File (t.getProperty ("drumFile").toString())))
                {
                    d->name = t.getProperty ("drumName", d->name).toString();
                    setLaneDrum (l, std::move (d), false);          // its knobs came back with the parameters
                    compareLane (l, t.getProperty ("playSample", false));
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
