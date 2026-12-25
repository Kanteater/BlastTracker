// Offline engine test: drives the real processor with a fake host clock and an
// impulse sample, then checks hits land on the expected sample frames.
// Build: see Tests/run_engine_test.sh
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

// Counts memory requests, to prove that playing makes none (they can make audio stutter).
static std::atomic<int> allocations { 0 };
void* operator new (std::size_t n) { ++allocations; if (void* p = std::malloc (n)) return p; throw std::bad_alloc(); }
void operator delete (void* p) noexcept { std::free (p); }
void operator delete (void* p, std::size_t) noexcept { std::free (p); }

struct FakeHost : juce::AudioPlayHead
{
    double ppq = 0, bpm = 120; bool playing = true;
    juce::Optional<PositionInfo> getPosition() const override
    {
        PositionInfo p; p.setBpm (bpm); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p;
    }
};

static int failures = 0;
static void check (bool ok, const juce::String& what)
{
    std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl;
    if (! ok) ++failures;
}

static std::vector<int> run (PIGTrackerAudioProcessor& p, FakeHost& host, bool sync, int totalSamples,
                             std::vector<int> blockSizes, std::vector<float>* amps = nullptr)
{
    const double sr = 48000.0;
    p.params.getParameter ("sync")->setValueNotifyingHost (sync ? 1.0f : 0.0f);
    p.params.getParameter ("play")->setValueNotifyingHost (0.0f);
    juce::AudioBuffer<float> buf (2, 4096); juce::MidiBuffer midi;
    host.playing = false;
    buf.setSize (2, 64); p.processBlock (buf, midi);           // stop -> resets both clocks
    host.playing = true;
    p.params.getParameter ("play")->setValueNotifyingHost (sync ? 0.0f : 1.0f);
    host.ppq = 0;
    std::vector<int> onsets;
    int done = 0, bi = 0;
    while (done < totalSamples)
    {
        const int n = juce::jmin (blockSizes[(size_t) (bi++ % (int) blockSizes.size())], totalSamples - done);
        buf.setSize (2, n, false, false, true);
        p.processBlock (buf, midi);
        for (int i = 0; i < n; ++i)
            if (std::abs (buf.getSample (0, i)) > 0.01f) { onsets.push_back (done + i); if (amps) amps->push_back (buf.getSample (0, i)); }
        done += n;
        host.ppq += n * host.bpm / 60.0 / sr;
    }
    return onsets;
}

static juce::File writeWav (const juce::String& name, const juce::AudioBuffer<float>& b)
{
    auto f = juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp")).getChildFile (name);
    f.deleteFile();
    std::unique_ptr<juce::OutputStream> os (f.createOutputStream().release());
    juce::WavAudioFormat fmt;
    auto w = fmt.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (48000).withNumChannels (1).withBitsPerSample (32));
    if (w) w->writeFromAudioSampleBuffer (b, 0, b.getNumSamples());
    return f;
}

static void clearAll (PIGTrackerAudioProcessor& p)
{
    for (int r = 0; r < pt::kMaxRows; ++r) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (r, l, [] (pt::Cell& c) { c.clear(); });
}

// What the plugin plays from the given beat, whatever the host's block sizes. It is one long stretch of samples.
static std::vector<float> play (PIGTrackerAudioProcessor& p, FakeHost& host, int total, std::vector<int> blocks, double fromBeat = 0, double sr = 48000)
{
    p.params.getParameter ("sync")->setValueNotifyingHost (1.0f);
    juce::AudioBuffer<float> buf (2, 4096); juce::MidiBuffer midi;
    p.prepareToPlay (sr, 4096);
    host.playing = false; buf.setSize (2, 64); p.processBlock (buf, midi);
    host.playing = true;
    std::vector<float> out;
    for (int done = 0, i = 0; done < total;)
    {
        const int n = juce::jmin (blocks[(size_t) (i++ % (int) blocks.size())], total - done);
        buf.setSize (2, n, false, false, true);
        host.ppq = fromBeat + done * host.bpm / 60.0 / sr;
        p.processBlock (buf, midi);
        for (int k = 0; k < n; ++k) out.push_back (buf.getSample (0, k));
        done += n;
    }
    return out;
}

static juce::File wav() { return juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp")).getChildFile ("pig_impulse.wav"); }

static float peakOf (const std::vector<float>& a, int from, int to)
{
    float m = 0; for (int i = from; i < juce::jmin (to, (int) a.size()); ++i) m = juce::jmax (m, std::abs (a[(size_t) i])); return m;
}

// How far apart two stretches are, in dB below the first one's level. -200: the same.
static double apart (const std::vector<float>& a, const std::vector<float>& b, int fromA, int fromB, int num)
{
    double e = 0, s = 1.0e-30;
    for (int i = 0; i < num; ++i) { const double x = a[(size_t) (fromA + i)], y = b[(size_t) (fromB + i)]; e += (x - y) * (x - y); s += x * x; }
    return 10.0 * std::log10 (e / s + 1.0e-20);
}

static void drumTests()
{
    const auto files = pt::drumfile::all (pt::drumfile::folder());
    std::cout << "--- drums: " << files.size() << " files in " << pt::drumfile::folder().getFullPathName() << std::endl;
    if (files.isEmpty()) { std::cout << "      no drums there, skipped" << std::endl; return; }
    auto find = [&] (const juce::String& n) { for (auto& f : files) if (f.getFileNameWithoutExtension().containsIgnoreCase (n)) return f; return files[0]; };
    const auto kick = find ("Kick, SM"), snare = find ("Snare, SM"), znare = find ("Znare");
    const int beat = 24000, row = 6000;

    auto pHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *pHeap; FakeHost h; p.setPlayHead (&h);
    p.setPlayConfigDetails (0, 2, 48000, 4096); p.prepareToPlay (48000, 4096);
    auto fresh = [&] { clearAll (p); };
    auto hit = [&] (int r, int l, int vol = 64, int note = 60, std::function<void (pt::Cell&)> fx = [] (pt::Cell&) {})
    { p.editCell (r, l, [=] (pt::Cell& c) { c.note = (int16_t) note; c.instrument = (uint8_t) (l + 1); c.volume = (int8_t) vol; fx (c); }); };
    auto set = [&] (int lane, int knob, float v)
    { auto* q = p.params.getParameter (PIGTrackerAudioProcessor::knobParamId (lane, knob)); q->setValueNotifyingHost (q->convertTo0to1 (v)); };
    auto get = [&] (int lane, int knob) { return p.params.getRawParameterValue (PIGTrackerAudioProcessor::knobParamId (lane, knob))->load(); };
    namespace K = pt::knobs;

    bool all = true; for (auto& f : files) all = p.loadLaneDrum (0, f) && p.lane (0).name.isNotEmpty() && all;
    check (all, "every drum in the folder loads");
    check (! p.loadLaneDrum (0, juce::File ("/dev/null")), "something that isn't a drum is refused");

    // Timing: the first sound comes on the hit's own sample (kick and snare start within 1 ms).
    p.loadLaneDrum (0, kick); p.loadLaneDrum (1, snare);
    fresh(); hit (4, 0); hit (8, 1);
    auto a = play (p, h, 3 * beat, { 512 });
    auto first = [&] (int from) { for (int i = from; i < (int) a.size(); ++i) if (std::abs (a[(size_t) i]) > 1.0e-4f) return i; return -1; };
    const int on = first (0);
    check (on >= 4 * row && on <= 4 * row + 48, "a drum starts on its row (row at 24000, first sound at " + juce::String (on) + ")");

    // The same on every play, at any block size.
    fresh();
    for (int r = 0; r < 64; ++r) { if (r % 2 == 0) hit (r, 0, 40 + r % 20); if (r % 4 == 2) hit (r, 1, 64 - r % 30); }
    hit (15, 1, 50, 60, [] (pt::Cell& c) { c.setRetrig (2); });
    a = play (p, h, 8 * beat, { 512 });
    auto b = play (p, h, 8 * beat, { 512 });
    check (a == b, "every play gives exactly the same sound");
    b = play (p, h, 8 * beat, { 100, 333, 517, 64, 1024, 7 });
    check (apart (a, b, 0, 0, (int) a.size()) < -120, "block sizes don't matter (" + juce::String (apart (a, b, 0, 0, (int) a.size()), 0) + " dB apart)");
    b = play (p, h, 4 * beat, { 512 }, 4.0);          // start in the middle: once earlier hits have rung out, the same again
    { fresh(); hit (0, 0); hit (32, 0); hit (40, 1);
      a = play (p, h, 12 * beat, { 512 }); b = play (p, h, 4 * beat, { 333 }, 8.0);
      check (apart (a, b, 8 * beat, 0, 4 * beat) < -100, "starting halfway plays the same hits (" + juce::String (apart (a, b, 8 * beat, 0, 4 * beat), 0) + " dB apart)"); }

    // Hits differ from each other, but not when the variation is off (a kick's little bit of hiss still does).
    fresh(); hit (0, 1); hit (16, 1); hit (32, 1);
    a = play (p, h, 12 * beat, { 512 });
    const double vary = apart (a, a, 0, 4 * beat, beat);
    auto edited = [&] { hit (16, 1, 30); return play (p, h, 12 * beat, { 512 }); }();
    check (vary > -30, "two equal hits sound a little different (" + juce::String (vary, 1) + " dB)");
    check (apart (a, edited, 8 * beat, 8 * beat, beat) < -120, "changing one hit leaves the others alone");
    hit (16, 1);
    a = play (p, h, 20 * beat, { 512 });
    check (apart (a, a, 0, 16 * beat, beat) > -30, "the second time around differs from the first");

    // Volume is strength: a soft hit isn't just the loud one turned down. "Steps only change volume": it is.
    set (1, K::Variation, 0); set (1, K::Noise, -30); set (1, K::Wires, -30);
    auto shape = [&] { fresh(); hit (0, 1, 64); hit (16, 1, 20); auto v = play (p, h, 6 * beat, { 512 });
                       double c = 0, e = 1e-30, f = 1e-30; for (int i = 0; i < beat; ++i) { double x = v[(size_t) i], y = v[(size_t) (4 * beat + i)]; c += x * y; e += x * x; f += y * y; }
                       const double gain = c / e; double left = 0; for (int i = 0; i < beat; ++i) left += std::pow (v[(size_t) (4 * beat + i)] - gain * v[(size_t) i], 2);
                       return std::pair (10 * std::log10 (left / f + 1e-20), 20 * std::log10 (std::abs (gain) + 1e-20)); };
    const auto struck = shape(); set (1, K::Flat, 1); const auto flat = shape();
    check (struck.first > -15 && flat.first < -60, "soft hits have their own tone (" + juce::String (struck.first, 0) + " dB from a quieter copy), with the switch only their volume changes ("
                                                   + juce::String (flat.first, 0) + ")");
    check (std::abs (flat.second + 21.0 * 44 / 64) < .3, "volume range is 21 dB (volume 20 comes out " + juce::String (flat.second, 1) + " dB down)");
    p.resetLaneDrum (1);
    check (get (1, K::Flat) < .5f && std::abs (get (1, K::Variation) - 100.0f) < .01f && std::abs (get (1, K::Noise)) < .01f, "\"As made\" puts the knobs back (variation "
           + juce::String (get (1, K::Variation), 6) + ", noise " + juce::String (get (1, K::Noise), 6) + ")");
    fresh(); hit (0, 1, 0); check (peakOf (play (p, h, beat, { 512 }), 0, beat) == 0, "volume 0 is silent");

    // Znare's own settings come with it; loading another drum clears them.
    p.loadLaneDrum (2, znare);
    const bool own = std::abs (get (2, K::Release) - 240.0f) < 1.0f && get (2, K::Gate) < 1000.0f;
    p.loadLaneDrum (2, snare);
    check (own && get (2, K::Release) == 100.0f && get (2, K::Gate) >= 1000.0f, "a drum brings its settings, the next one starts clean");

    // Cut, choke, sample lanes next to drum lanes.
    p.loadLaneDrum (2, znare); set (2, K::Ring, 400);
    fresh(); hit (0, 2); p.editCell (2, 2, [] (pt::Cell& c) { c.note = pt::kNoteCut; });
    a = play (p, h, beat, { 512 });
    check (peakOf (a, row, 2 * row) > 0.001f && peakOf (a, 2 * row + 300, beat) < 1.0e-5f, "note cut stops a drum");
    { juce::AudioBuffer<float> dc (1, 48000); for (int i = 0; i < 48000; ++i) dc.setSample (0, i, 0.5f);
      auto vol = [&] (int lane, bool on) { auto* q = p.params.getParameter ("lane" + juce::String (lane + 1) + "_vol"); q->setValueNotifyingHost (on ? q->getDefaultValue() : 0.0f); };
      p.loadLaneSample (3, writeWav ("pig_dc.wav", dc)); p.loadLaneDrum (4, znare);          // lanes 4 and 5 are the hi-hats, which choke each other
      set (4, K::Ring, 400);
      fresh(); hit (0, 3); hit (2, 4); hit (4, 3); vol (4, false);          // listening to the sample only
      a = play (p, h, beat, { 512 });
      const float s1 = peakOf (a, row, 2 * row), s2 = peakOf (a, 2 * row + 400, 4 * row);
      vol (4, true); vol (3, false);                                         // and to the drum only
      a = play (p, h, 2 * beat, { 512 });
      const float d1 = peakOf (a, 3 * row, 4 * row), d2 = peakOf (a, 4 * row + 400, 2 * beat);
      check (s1 > 0.3f && s2 < 1.0e-4f && d1 > 0.001f && d2 < 1.0e-4f, "drums and samples choke each other (" + juce::String (s1, 4) + " to " + juce::String (s2, 4) + ", " + juce::String (d1, 4) + " to " + juce::String (d2, 4) + ")");
      vol (3, true);
      const bool was = p.lane (4).drum != nullptr; p.loadLaneSample (4, writeWav ("pig_dc.wav", dc));
      check (was && p.lane (4).drum == nullptr && p.lane (4).sample != nullptr, "a sample replaces a drum"); }

    // Notes change the pitch. Like a sampler: an octave up is the same thing at double speed. Otherwise: the same tones an octave up.
    { set (0, K::Variation, 0); set (0, K::Noise, -30);
      auto one = [&] (int note, int num) { fresh(); hit (0, 0, 64, note); return play (p, h, num, { 512 }); };
      auto middle = [] (const std::vector<float>& v) { double sum = 1e-30, at = 0; for (double f = 20; f < 1200; f *= 1.01) { double c = 0, d = 0; for (size_t i = 0; i < v.size(); ++i)          // the average pitch of all its tones
                    { c += v[i] * std::cos (2 * juce::MathConstants<double>::pi * f * (double) i / 48000); d += v[i] * std::sin (2 * juce::MathConstants<double>::pi * f * (double) i / 48000); } sum += (c * c + d * d) * f; at += (c * c + d * d) * f * std::log2 (f); } return std::pow (2.0, at / sum); };
      const auto low = one (60, 9600), high = one (72, 4800);
      std::vector<float> twice; for (size_t i = 0; i < 4800; ++i) twice.push_back (low[2 * i]);
      check (apart (twice, high, 0, 0, 4800) < -30, "like a sampler, an octave up is the same drum at double speed (" + juce::String (apart (twice, high, 0, 0, 4800), 0) + " dB apart)");
      set (0, K::Sampler, 0); set (0, K::Bend, 0);
      const double f1 = middle (one (60, 9600)), f2 = middle (one (72, 9600));
      check (std::abs (f2 / f1 - 2) < .25, "otherwise only the pitch moves (" + juce::String (f1, 0) + " to " + juce::String (f2, 0) + " Hz)");
      p.resetLaneDrum (0); }

    // MIDI plays drums too, the same on every play.
    { fresh(); auto midiPlay = [&] { juce::AudioBuffer<float> buf (2, 512); juce::MidiBuffer m; p.prepareToPlay (48000, 512); h.playing = true; std::vector<float> o;
        for (int i = 0; i < 40; ++i) { h.ppq = i * 512 / 24000.0; m.clear(); if (i % 10 == 0) m.addEvent (juce::MidiMessage::noteOn (1, p.lane (1).midiNote, (juce::uint8) 90), 17);
                                       p.processBlock (buf, m); for (int k = 0; k < 512; ++k) o.push_back (buf.getSample (0, k)); } return o; };
      const auto x = midiPlay(), y = midiPlay();
      check (peakOf (x, 0, 5000) > 0.01f && peakOf (x, 0, 17) == 0 && x == y, "MIDI notes play drums, the same every time"); }

    // Saving with the project: the drum itself goes along, and turned knobs stay turned.
    { set (0, K::Tune, -3.5f); set (0, K::Clip, 12); set (1, K::Overlap, 1); fresh(); hit (0, 0); hit (4, 1, 50); hit (9, 0, 30);
      a = play (p, h, 4 * beat, { 512 });
      juce::MemoryBlock mb; p.getStateInformation (mb);
      auto qHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& q = *qHeap; FakeHost h2; q.setPlayHead (&h2); q.setPlayConfigDetails (0, 2, 48000, 4096); q.prepareToPlay (48000, 4096);
      q.setStateInformation (mb.getData(), (int) mb.getSize());
      b = play (q, h2, 4 * beat, { 512 });
      check (q.lane (0).drum != nullptr && q.lane (0).name == p.lane (0).name && apart (a, b, 0, 0, (int) a.size()) < -100, "a saved project comes back with the same drums, knobs and sound ("
             + juce::String (apart (a, b, 0, 0, (int) a.size()), 0) + " dB apart, " + juce::String (mb.getSize() / 1024) + " KB)");
      { p.loadLaneSample (6, wav()); p.loadLaneDrum (6, snare); p.compareLane (6, true); juce::MemoryBlock m2; p.getStateInformation (m2);
        auto cHeap = std::make_unique<PIGTrackerAudioProcessor>(); cHeap->setStateInformation (m2.getData(), (int) m2.getSize());
        const bool sampleOn = cHeap->lane (6).playSample && cHeap->lane (6).drum != nullptr && cHeap->lane (6).name == p.lane (6).sample->name; cHeap->compareLane (6, false);
        check (sampleOn && cHeap->lane (6).playingDrum() != nullptr && cHeap->lane (6).name == p.lane (6).drum->name, "a lane set to its sample is saved that way, and the drum is still there"); }
      const auto out = wav().getSiblingFile ("Test drum.blastdrum");
      check (p.saveLaneDrum (0, out) && q.loadLaneDrum (4, out) && std::abs (q.params.getRawParameterValue (PIGTrackerAudioProcessor::knobParamId (4, K::Tune))->load() + 3.5f) < .02f
             && q.lane (4).name == "Test drum" && q.lane (4).drum->start.size() == 2, "\"Save as\" keeps the knobs");
      p.loadLaneDrum (0, kick); p.loadLaneDrum (1, snare); }

    // Nothing is requested from the system while playing, and other sample rates work.
    { fresh(); for (int r = 0; r < 64; ++r) for (int l = 0; l < 8; ++l) if (r == 0) p.loadLaneDrum (l, l % 2 ? snare : kick);
      for (int r = 0; r < 64; ++r) for (int l = 0; l < 8; ++l) { hit (r, l, 64 - (r * 7 + l * 5) % 50); }
      for (int l = 0; l < 8; ++l) { set (l, K::Overlap, 1); if (l > 5) { set (l, K::Clip, 9); set (l, K::Crunch, 50); } }
      p.prepareToPlay (48000, 512); juce::AudioBuffer<float> buf (2, 512); juce::MidiBuffer m; h.playing = true; float top = 0; bool bad = false; double worst = 0;
      const int before = allocations; int made = 0; const auto t0 = juce::Time::getMillisecondCounterHiRes();
      for (int i = 0; i < 1500; ++i) { h.ppq = i * 512 / 24000.0; const auto t = juce::Time::getMillisecondCounterHiRes(); const int n0 = allocations; p.processBlock (buf, m); made += allocations - n0;
                                       worst = juce::jmax (worst, juce::Time::getMillisecondCounterHiRes() - t); for (int k = 0; k < 512; ++k) { const float v = buf.getSample (0, k); bad = bad || ! std::isfinite (v); top = juce::jmax (top, std::abs (v)); } }
      juce::ignoreUnused (before);
      const double took = juce::Time::getMillisecondCounterHiRes() - t0;
      check (made == 0, "playing asks the system for no memory (" + juce::String (made) + " times)");
      check (! bad, "no broken numbers with 64 hits a second");
      std::cout << "      8 lanes of drums on every row, ringing over each other: " << juce::String (100 * took / (1500 * 512 / 48.0), 1) << " % of one core on average, worst block "
                << juce::String (100 * worst / (512 / 48.0), 0) << " % (slow test build), peak " << top << std::endl;
      fresh(); hit (0, 0); bool rates = true;
      for (double sr : { 44100.0, 88200.0, 96000.0, 192000.0 }) { const auto v = play (p, h, 20000, { 512 }, 0, sr); const float pk = peakOf (v, 0, 20000); rates = rates && pk > .05f && pk < 4; }
      check (rates, "44.1, 88.2, 96 and 192 kHz play"); }
}

int main()
{
    juce::ScopedJuceInitialiser_GUI init;
    // Impulse sample
    auto wav = juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp")).getChildFile ("pig_impulse.wav");
    {
        juce::AudioBuffer<float> b (1, 8); b.clear(); b.setSample (0, 0, 1.0f);
        wav.deleteFile();
        std::unique_ptr<juce::OutputStream> os (wav.createOutputStream().release());
        juce::WavAudioFormat fmt;
        auto w = fmt.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (48000).withNumChannels (1).withBitsPerSample (32));
        if (w == nullptr) { std::cout << "FAIL  could not write impulse wav" << std::endl; return 1; }
        w->writeFromAudioSampleBuffer (b, 0, 8);
    }

    auto pHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *pHeap;
    FakeHost host; p.setPlayHead (&host);
    p.setPlayConfigDetails (0, 2, 48000, 512);
    p.prepareToPlay (48000, 512);
    check (p.loadLaneSample (0, wav), "load impulse sample");

    for (int r = 0; r < pt::kMaxRows; ++r) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (r, l, [] (pt::Cell& c) { c.clear(); });
    auto put = [&] (int row, std::function<void (pt::Cell&)> fx)
    { p.editCell (row, 0, [fx] (pt::Cell& c) { c.note = 60; c.instrument = 1; c.volume = 64; fx (c); }); };
    put (0, [] (pt::Cell&) {});
    put (5, [] (pt::Cell& c) { c.setDelay (3); });
    put (9, [] (pt::Cell& c) { c.setRetrig (2); });
    put (12, [] (pt::Cell& c) { c.volume = 32; });

    // 120 BPM, 4 rows/beat: row = 6000 samples? no: beat = 24000, row = 6000, tick = 1000
    const std::vector<int> expectOne { 0, 33000, 54000, 56000, 58000, 72000 };
    std::vector<int> expect;
    for (int loop = 0; loop < 2; ++loop) for (int e : expectOne) expect.push_back (e + loop * 64 * 6000);

    for (auto blocks : { std::vector<int> { 512 }, std::vector<int> { 100, 333, 517, 64, 1024 } })
    {
        std::vector<float> amps;
        auto got = run (p, host, true, 2 * 64 * 6000, blocks, &amps);
        check (got == expect, "sync: hits on exact frames (blocks " + juce::String (blocks.size()) + " sizes), got " + juce::String ((int) got.size()));
        if (got != expect) { for (int g : got) std::cout << g << " "; std::cout << std::endl; }
        else check (std::abs (amps[5] - 0.5f) < 1e-4f, "volume 32 plays at half");
        got = run (p, host, false, 2 * 64 * 6000, blocks);
        check (got == expect, "free mode: hits on exact frames");
    }

    // Requantize: 4 -> 3 -> 4 must give the same pattern back.
    auto snap = [&] { std::vector<std::tuple<int,int,int>> v; const auto& pt = p.pattern();
                      for (int r = 0; r < pt.rows; ++r) if (pt.at (r, 0).hasHit()) v.emplace_back (r, pt.at (r, 0).effect, pt.at (r, 0).param); return v; };
    const auto before = snap();
    p.setRowsPerBeat (3);
    check (p.pattern().rows == 48, "4->3 rows/beat scales length 64 -> 48");
    { auto got = run (p, host, true, 64 * 6000, { 512 });
      // musical times must match within half a tick at 3 rows/beat (tick = 24000/18 = 1333.3 samples)
      bool ok = got.size() == expectOne.size();
      // plain hits: within half a tick (667). The retriggered hit (2..4) can only snap to the
      // nearest row (half a row = 4000), since its effect column is busy.
      for (size_t i = 0; ok && i < got.size(); ++i) ok = std::abs (got[i] - expectOne[i]) <= ((i >= 2 && i <= 4) ? 4000 : 667);
      check (ok, "3 rows/beat keeps hits at their musical time (within half a tick)");
      if (! ok) { for (int g : got) std::cout << g << " "; std::cout << std::endl; } }
    p.setRowsPerBeat (8);
    { auto got = run (p, host, true, 64 * 6000, { 512 });
      // At 8 rows/beat the row is half as long; the third retrigger now continues
      // on the next row via a Q-only cell, so timing is exact.
      const std::vector<int> expect8 = expectOne;
      check (got == expect8, "8 rows/beat (from original) exact");
      if (got != expect8) { for (int g : got) std::cout << g << " "; std::cout << std::endl; } }
    p.setRowsPerBeat (4);
    check (snap() == before, "4 -> 3 -> 8 -> 4 gives the original pattern back");

    // State round trip
    juce::MemoryBlock mb; p.getStateInformation (mb);
    auto qHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& q = *qHeap; q.setStateInformation (mb.getData(), (int) mb.getSize());
    bool same = q.pattern().rows == p.pattern().rows && q.lane (0).sample && q.lane (0).sample->file == wav;
    for (int r = 0; r < p.pattern().rows; ++r) same = same && q.pattern().at (r, 0).note == p.pattern().at (r, 0).note
                                                       && q.pattern().at (r, 0).param == p.pattern().at (r, 0).param;
    check (same, "state save/restore keeps pattern and sample path");

    // Phase 2 -------------------------------------------------------------
    {
        auto sHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& s = *sHeap; FakeHost h; s.setPlayHead (&h);
        s.setPlayConfigDetails (0, 2, 48000, 512); s.prepareToPlay (48000, 512);
        s.loadLaneSample (0, wav);
        auto hit = [&] (int row, std::function<void (pt::Cell&)> fx = [] (pt::Cell&) {})
        { s.editCell (row, 0, [fx] (pt::Cell& c) { c.note = 60; c.instrument = 1; fx (c); }); };

        // Song mode: pattern 0 = 16 rows at 4/beat, pattern 1 = 6 rows at 3/beat; order 0,1,0.
        clearAll (s); s.setPatternRows (16); hit (0);
        s.newPattern(); clearAll (s); s.setRowsPerBeat (3); s.setPatternRows (6); hit (0); hit (3);
        s.setOrderPattern (0, 0); s.insertOrder (1); s.setOrderPattern (1, 1); s.insertOrder (2); s.setOrderPattern (2, 0);
        check (s.song().order == std::vector<int> ({ 0, 1, 0 }), "order list editing gives 0,1,0");
        s.params.getParameter ("songMode")->setValueNotifyingHost (1.0f);
        auto got = run (s, h, true, 250000, { 100, 333, 517, 64, 1024 });
        const std::vector<int> want { 0, 96000, 120000, 144000, 240000 };
        check (got == want, "song mode plays the order list across patterns with different grids");
        if (got != want) { for (int g : got) std::cout << g << " "; std::cout << std::endl; }

        // Pattern mode loops the edited pattern only (pattern 1: 2 beats long).
        s.params.getParameter ("songMode")->setValueNotifyingHost (0.0f);
        got = run (s, h, true, 100000, { 512 });
        check (got == std::vector<int> ({ 0, 24000, 48000, 72000, 96000 }), "pattern mode loops the edited pattern");

        // Q on a row without a note continues the note above.
        s.setEditPattern (0); clearAll (s);
        hit (0, [] (pt::Cell& c) { c.setRetrig (3); });
        s.editCell (1, 0, [] (pt::Cell& c) { c.setRetrig (3); });
        got = run (s, h, true, 6000 * 4, { 512 });
        check (got == std::vector<int> ({ 0, 3000, 6000, 9000 }), "Q-only row continues retriggering");
        if (got != std::vector<int> ({ 0, 3000, 6000, 9000 })) { for (int g : got) std::cout << g << " "; std::cout << std::endl; }

        // Pitch: a sample with clicks at frames 0 and 100, played at C-6, has its second click at 50.
        juce::AudioBuffer<float> two (1, 200); two.clear(); two.setSample (0, 0, 1.0f); two.setSample (0, 100, 1.0f);
        s.loadLaneSample (0, writeWav ("pig_two.wav", two));
        clearAll (s); hit (0, [] (pt::Cell& c) { c.note = 72; });
        got = run (s, h, true, 1000, { 512 });
        check (got == std::vector<int> ({ 0, 50 }), "note C-6 plays an octave up");

        // Note cut: a long DC sample stops shortly after ^^^.
        juce::AudioBuffer<float> dc (1, 48000); dc.clear(); for (int i = 0; i < 48000; ++i) dc.setSample (0, i, 0.5f);
        s.loadLaneSample (0, writeWav ("pig_dc.wav", dc));
        clearAll (s); hit (0); s.editCell (2, 0, [] (pt::Cell& c) { c.note = pt::kNoteCut; });
        got = run (s, h, true, 20000, { 512 });
        check (! got.empty() && got.front() == 0 && got.back() < 12000 + 200, "note cut stops the lane (last sound at " + juce::String (got.empty() ? -1 : got.back()) + ")");

        // Insert/delete row in one channel
        clearAll (s); hit (4);
        s.insertRow (2, 0);
        bool ok = s.pattern().at (5, 0).hasHit() && ! s.pattern().at (4, 0).hasHit();
        s.deleteRow (2, 0);
        ok = ok && s.pattern().at (4, 0).hasHit();
        check (ok, "insert/delete row shifts only that channel");

        // Transport keys: play from row 8 of a 16-row pattern (hits on rows 8 and 12).
        {
            s.loadLaneSample (0, wav);
            clearAll (s); hit (8); hit (12);
            s.params.getParameter ("sync")->setValueNotifyingHost (1.0f);
            s.params.getParameter ("songMode")->setValueNotifyingHost (0.0f);
            s.playPatternFrom (8);
            const bool syncOff = s.params.getRawParameterValue ("sync")->load() < 0.5f;
            juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m; std::vector<int> on; int done = 0;
            for (int i = 0; i < 100; ++i)
            {
                s.processBlock (b, m);
                for (int k = 0; k < 512; ++k) if (std::abs (b.getSample (0, k)) > 0.01f) on.push_back (done + k);
                done += 512;
            }
            // pattern 0 is 16 rows = 4 beats at 120 BPM; row 8 starts at 0, row 12 at 24000, loop row 8 again at 96000
            check (syncOff && on.size() >= 2 && on[0] == 0 && on[1] == 24000, "F7-style play from row 8 starts there, sync off");
            s.stopPlayback();
            s.processBlock (b, m);
            check (s.playRow.load() == -1, "stop key stops playback");
        }

        // State keeps patterns, order list and the edited pattern
        juce::MemoryBlock mb2; s.getStateInformation (mb2);
        auto tHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& t = *tHeap; t.setStateInformation (mb2.getData(), (int) mb2.getSize());
        check (t.song().patterns.size() == 2 && t.song().order == s.song().order
               && t.song().patterns[1].rowsPerBeat == 3 && t.editPatternIndex() == s.editPatternIndex(),
               "state keeps patterns, order list and edited pattern");
    }

    drumTests();

    // Default kit and beat: audible and not clipping.
    {
        auto dHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& d = *dHeap; FakeHost h2; d.setPlayHead (&h2);
        d.setPlayConfigDetails (0, 2, 48000, 512); d.prepareToPlay (48000, 512);
        d.params.getParameter ("sync")->setValueNotifyingHost (0.0f);
        d.params.getParameter ("play")->setValueNotifyingHost (1.0f);
        juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m; float peak = 0; double sum = 0; int count = 0;
        for (int i = 0; i < 48000 * 8 / 512; ++i)
        {
            d.processBlock (b, m);
            peak = juce::jmax (peak, b.getMagnitude (0, 512));
            for (int s = 0; s < 512; ++s) { sum += b.getSample (0, s) * b.getSample (0, s); ++count; }
        }
        const double rmsDb = juce::Decibels::gainToDecibels (std::sqrt (sum / count));
        std::cout << "      default beat peak " << peak << ", RMS " << rmsDb << " dB" << std::endl;
        check (peak > 0.3f && peak < 1.0f, "default beat is audible and does not clip");
    }

    // Editor snapshot for eyeballing the layout (written next to the impulse wav).
    {
        auto dHeap = std::make_unique<PIGTrackerAudioProcessor>(); auto& d = *dHeap;
        d.editCell (5, 1, [] (pt::Cell& c) { c.note = 60; c.instrument = 2; c.volume = 40; c.setDelay (3); });
        d.editCell (14, 1, [] (pt::Cell& c) { c.note = 60; c.instrument = 2; c.volume = 64; c.setRetrig (2, 3); });
        d.editCell (16, 3, [] (pt::Cell& c) { c.note = pt::kNoteCut; });
        d.editCell (15, 1, [] (pt::Cell& c) { c.setRetrig (2, 3); });
        auto snapshot = [&] (int view, const char* name)
        {
            d.viewMode = view;
            std::unique_ptr<juce::AudioProcessorEditor> ed (d.createEditor());
            auto img = ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f);
            auto png = wav.getSiblingFile (name);
            png.deleteFile();
            juce::FileOutputStream fos (png);
            juce::PNGImageFormat().writeImageToStream (img, fos);
            std::cout << "      editor snapshot: " << png.getFullPathName() << std::endl;
        };
        // F8: first press stops, second press (stopped) does not restart.
        {
            d.params.getParameter ("sync")->setValueNotifyingHost (0.0f);
            d.params.getParameter ("play")->setValueNotifyingHost (1.0f);
            std::unique_ptr<juce::AudioProcessorEditor> ed (d.createEditor());
            ed->keyPressed (juce::KeyPress (juce::KeyPress::F8Key));
            const bool stopped = d.params.getRawParameterValue ("play")->load() < 0.5f;
            ed->keyPressed (juce::KeyPress (juce::KeyPress::F8Key));
            check (stopped && d.params.getRawParameterValue ("play")->load() < 0.5f, "F8 stops; F8 again stays stopped");
        }
        // Backslash: start and stop, from every view; only with Sync off, and not together with Cmd.
        {
            auto play = [&] { return d.params.getRawParameterValue ("play")->load() > 0.5f; };
            auto sync = [&] (float v) { d.params.getParameter ("sync")->setValueNotifyingHost (v); };
            std::function<juce::Component* (juce::Component&, int)> view = [&] (juce::Component& c, int which) -> juce::Component*
            {
                for (auto* k : c.getChildren())
                {
                    if ((which == 1 && dynamic_cast<TrackerView*> (k) != nullptr) || (which == 2 && dynamic_cast<PianoRollView*> (k) != nullptr)) return k;
                    if (auto* f = view (*k, which)) return f;
                }
                return nullptr;
            };
            const juce::KeyPress slash ('\\', {}, '\\'); bool toggles = true, left = true, quiet = true;
            for (int v = 0; v < 3; ++v)
            {
                d.viewMode = v; sync (0); d.params.getParameter ("play")->setValueNotifyingHost (0);
                std::unique_ptr<juce::AudioProcessorEditor> ed (d.createEditor());
                const auto before = d.pattern();
                if (auto* w = view (*ed, v))          // the view sees it first, whichever column the cursor is in
                    for (int i = 0; i < 9; ++i) { left = left && ! w->keyPressed (slash); if (v == 1) w->keyPressed (juce::KeyPress (juce::KeyPress::rightKey)); }
                else left = left && v == 0;
                left = left && d.pattern() == before;
                ed->keyPressed (slash); toggles = toggles && play(); ed->keyPressed (slash); toggles = toggles && ! play();
                quiet = quiet && ! ed->keyPressed (juce::KeyPress ('\\', juce::ModifierKeys::commandModifier, '\\')) && ! play();
                sync (1); quiet = quiet && ! ed->keyPressed (slash) && ! play(); sync (0);
            }
            check (toggles, "backslash starts and stops, from all three views"); check (left, "no view uses backslash for anything else"); check (quiet, "it leaves Cmd and a synced plugin alone");
            d.viewMode = 0;
            // It goes on from the row where it stopped, in a pattern and in a song; with Shift from the top.
            const juce::KeyPress top_ ('|', juce::ModifierKeys::shiftModifier, '|'), f8 (juce::KeyPress::F8Key);
            juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m; d.setPlayConfigDetails (0, 2, 48000, 512); d.prepareToPlay (48000, 512);
            auto run = [&] (int blocks) { for (int i = 0; i < blocks; ++i) { b.clear(); d.processBlock (b, m); } };
            std::unique_ptr<juce::AudioProcessorEditor> ed (d.createEditor());
            d.setOrderPattern (0, 0); d.insertOrder (0);          // the same pattern twice
            const bool twice = d.song().order.size() >= 2;
            for (float song : { 0.0f, 1.0f })
            {
                d.params.getParameter ("songMode")->setValueNotifyingHost (song); d.forgetPosition(); run (1);
                const int perPattern = (int) (d.pattern().lengthInBeats() * 60.0 / d.shownBpm.load() * 48000 / 512);
                ed->keyPressed (top_); run (song > 0 ? perPattern + 100 : 100); const int row = d.playRow.load(), order = d.playOrder.load();
                ed->keyPressed (slash); run (3); const bool stopped = ! play() && d.playRow.load() < 0;
                ed->keyPressed (slash); run (1); const int again = d.playRow.load(), orderAgain = d.playOrder.load();
                run (60); const bool goes = d.playRow.load() > row;
                ed->keyPressed (top_); run (2); ed->keyPressed (top_); run (1); const int top = d.playRow.load(), topOrder = d.playOrder.load();
                run (100); ed->keyPressed (f8); run (1); ed->keyPressed (f8); ed->keyPressed (slash); run (1); const int after = d.playRow.load();
                ed->keyPressed (top_); run (1);
                check (row > 2 && stopped && again == row && order == orderAgain && goes && (song == 0 || (twice && order == 1)), juce::String (song > 0 ? "song" : "pattern") + ": backslash stops, then goes on from row " + juce::String (row) + " (" + juce::String (again) + "), entry " + juce::String (order) + " (" + juce::String (orderAgain) + ")");
                check (top == 0 && topOrder <= 0 && after == 0, "with Shift from the top; after F8 twice it starts at the top without Shift too");
            }
            d.params.getParameter ("songMode")->setValueNotifyingHost (0);
        }
        snapshot (0, "pig_editor.png");
        snapshot (1, "pig_tracker.png");
        if (const auto f = pt::drumfile::all (pt::drumfile::folder()); ! f.isEmpty())
        {
            d.loadLaneDrum (0, f[0]); snapshot (0, "pig_drum.png");
            d.loadLaneDrum (1, f.getLast()); d.selectedLane = 1; d.panelMore = true; snapshot (0, "pig_drum_more.png");
        }
        std::unique_ptr<juce::AudioProcessorEditor> ed;
        ed.reset();
        std::cout << "      editor deleted" << std::endl;
    }
    std::cout << "      processor deleted" << std::endl;

    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
