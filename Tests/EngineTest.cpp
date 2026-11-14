// Offline engine test: drives the real processor with a fake host clock and an
// impulse sample, then checks hits land on the expected sample frames.
// Build: see Tests/run_engine_test.sh
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"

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

    PIGTrackerAudioProcessor p;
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
    PIGTrackerAudioProcessor q; q.setStateInformation (mb.getData(), (int) mb.getSize());
    bool same = q.pattern().rows == p.pattern().rows && q.lane (0).sample && q.lane (0).sample->file == wav;
    for (int r = 0; r < p.pattern().rows; ++r) same = same && q.pattern().at (r, 0).note == p.pattern().at (r, 0).note
                                                       && q.pattern().at (r, 0).param == p.pattern().at (r, 0).param;
    check (same, "state save/restore keeps pattern and sample path");

    // Phase 2 -------------------------------------------------------------
    {
        PIGTrackerAudioProcessor s; FakeHost h; s.setPlayHead (&h);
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
        PIGTrackerAudioProcessor t; t.setStateInformation (mb2.getData(), (int) mb2.getSize());
        check (t.song().patterns.size() == 2 && t.song().order == s.song().order
               && t.song().patterns[1].rowsPerBeat == 3 && t.editPatternIndex() == s.editPatternIndex(),
               "state keeps patterns, order list and edited pattern");
    }

    // Default kit and beat: audible and not clipping.
    {
        PIGTrackerAudioProcessor d; FakeHost h2; d.setPlayHead (&h2);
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
        PIGTrackerAudioProcessor d;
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
        snapshot (0, "pig_editor.png");
        snapshot (1, "pig_tracker.png");
        std::unique_ptr<juce::AudioProcessorEditor> ed;
        ed.reset();
        std::cout << "      editor deleted" << std::endl;
    }
    std::cout << "      processor deleted" << std::endl;

    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
