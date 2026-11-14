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
      // At 8 rows/beat the row is half as long, so only 2 of the 3 retriggers fit in it
      // (IT would need Q on the next row too; see notes/DESIGN.md "Known limits").
      const std::vector<int> expect8 { 0, 33000, 54000, 56000, 72000 };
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
        std::unique_ptr<juce::AudioProcessorEditor> ed (d.createEditor());
        auto img = ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f);
        auto png = wav.getSiblingFile ("pig_editor.png");
        png.deleteFile();
        juce::FileOutputStream fos (png);
        juce::PNGImageFormat().writeImageToStream (img, fos);
        std::cout << "      editor snapshot: " << png.getFullPathName() << std::endl;
        ed.reset();
        std::cout << "      editor deleted" << std::endl;
    }
    std::cout << "      processor deleted" << std::endl;

    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
