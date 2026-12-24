// Release-build check: processor load, how loud every drum comes out, and projects from before the drum engine.
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"

struct Host : juce::AudioPlayHead
{
    double ppq = 0; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override { PositionInfo p; p.setBpm (120.0); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p; }
};

static void clear (PIGTrackerAudioProcessor& p) { for (int r = 0; r < pt::kMaxRows; ++r) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (r, l, [] (pt::Cell& c) { c.clear(); }); }

int main()
{
    juce::ScopedJuceInitialiser_GUI init;
    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap; Host h; p.setPlayHead (&h);
    p.setPlayConfigDetails (0, 2, 48000, 512); p.prepareToPlay (48000, 512);
    p.params.getParameter ("sync")->setValueNotifyingHost (1.0f);
    const auto files = PIGTrackerAudioProcessor::drumFiles (pt::drumfile::folder());
    juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m;
    auto put = [&] (int r, int l, int v) { p.editCell (r, l, [=] (pt::Cell& c) { c.note = 60; c.instrument = (uint8_t) (l + 1); c.volume = (int8_t) v; }); };
    auto peak = [&] (int blocks) { float t = 0; h.playing = false; p.processBlock (b, m); h.playing = true;
                                   for (int i = 0; i < blocks; ++i) { h.ppq = i * 512 / 24000.0; p.processBlock (b, m); t = juce::jmax (t, b.getMagnitude (0, 0, 512)); } return t; };
    auto dB = [] (float v) { return juce::String (juce::Decibels::gainToDecibels (v), 1); };

    clear (p); put (0, 0, 64); std::cout << "built-in kick, full:  peak " << dB (peak (90)) << " dB\n";
    clear (p); put (0, 1, 64); std::cout << "built-in snare, full: peak " << dB (peak (90)) << " dB\n";
    clear (p); put (0, 0, 64);
    for (auto& f : files)
    {
        p.loadLaneDrum (0, f);
        juce::String line;
        for (int v : { 64, 40, 16 }) { put (0, 0, v); line << "  " << dB (peak (90)); }
        std::cout << f.getFileNameWithoutExtension().paddedRight (' ', 34) << " peak at volume 64, 40, 16:" << line << std::endl;
    }

    // Load: a kick and snare blast beat (16ths at 120), and eight lanes ringing over each other on every row.
    auto load = [&] (const char* name) { h.playing = true; double worst = 0; const int n = 4000; const auto t0 = juce::Time::getMillisecondCounterHiRes();
        for (int i = 0; i < n; ++i) { h.ppq = i * 512 / 24000.0; const auto t = juce::Time::getMillisecondCounterHiRes(); p.processBlock (b, m); worst = juce::jmax (worst, juce::Time::getMillisecondCounterHiRes() - t); }
        std::cout << name << juce::String (100 * (juce::Time::getMillisecondCounterHiRes() - t0) / (n * 512 / 48.0), 2) << " % of one core, worst block " << juce::String (100 * worst / (512 / 48.0), 1) << " %" << std::endl; };
    for (int l = 0; l < 8; ++l) p.loadLaneDrum (l, files[(l * 5) % files.size()]);
    clear (p); for (int r = 0; r < 64; ++r) { put (r, r % 2, 60); } load ("two drums, blast beat: ");
    for (int r = 0; r < 64; ++r) for (int l = 0; l < 8; ++l) put (r, l, 60);
    for (int l = 0; l < 8; ++l) p.params.getParameter (PIGTrackerAudioProcessor::knobParamId (l, pt::knobs::Overlap))->setValueNotifyingHost (1.0f);
    load ("eight drums on every row, ringing over each other: ");

    // The same, but as a DAW does it: a block every 10.67 ms on a real-time audio thread, for 10 s.
    {
        struct Audio : juce::Thread
        {
            Audio() : juce::Thread ("audio") {}
            std::function<void (int)> block; double worst = 0; int late = 0;
            void run() override
            {
                const double period = 512 / 48.0, t0 = juce::Time::getMillisecondCounterHiRes();
                for (int i = 0; i < 940; ++i)
                {
                    while (juce::Time::getMillisecondCounterHiRes() < t0 + i * period) wait (1);
                    const auto t = juce::Time::getMillisecondCounterHiRes(); block (i); const auto e = juce::Time::getMillisecondCounterHiRes();
                    worst = juce::jmax (worst, e - t); if (e > t0 + (i + 1) * period) ++late;
                }
            }
        } audio;
        audio.block = [&] (int i) { h.ppq = i * 512 / 24000.0; p.processBlock (b, m); };
        const bool rt = audio.startRealtimeThread (juce::Thread::RealtimeOptions().withApproximateAudioProcessingTime (512, 48000));
        audio.waitForThreadToExit (20000);
        std::cout << "the same as in a DAW" << (rt ? "" : " (but without real-time priority)") << ": worst block " << juce::String (100 * audio.worst / (512 / 48.0), 1) << " %, blocks too late: " << audio.late << " of 940" << std::endl;
    }

    // A project from before: the same state without anything the drum engine added.
    auto oldHeap = std::make_unique<PIGTrackerAudioProcessor>(); juce::MemoryBlock mb; oldHeap->getStateInformation (mb);
    oldHeap->editCell (3, 2, [] (pt::Cell& c) { c.note = 64; c.instrument = 3; }); oldHeap->params.getParameter ("lane2_vol")->setValueNotifyingHost (.4f); oldHeap->getStateInformation (mb);
    auto tree = juce::ValueTree::fromXml (*juce::AudioProcessor::getXmlFromBinary (mb.getData(), (int) mb.getSize()));
    int gone = 0;
    std::function<void (juce::ValueTree)> strip = [&] (juce::ValueTree t) { for (int i = t.getNumChildren(); --i >= 0;) { auto c = t.getChild (i); if (c.getProperty ("id").toString().contains ("_x_")) { t.removeChild (i, nullptr); ++gone; } else strip (c); } };
    strip (tree); for (auto* q : { "selectedLane", "panelOpen", "panelMore" }) tree.removeProperty (q, nullptr);
    juce::MemoryBlock old; juce::AudioProcessor::copyXmlToBinary (*tree.createXml(), old);
    auto newHeap = std::make_unique<PIGTrackerAudioProcessor>(); newHeap->setStateInformation (old.getData(), (int) old.getSize());
    bool ok = gone == pt::kMaxLanes * pt::knobs::Count, same = true;
    if (! ok) std::cout << gone << " settings taken out, expected " << pt::kMaxLanes * pt::knobs::Count << std::endl;
    for (int l = 0; l < pt::kMaxLanes; ++l) for (int k = 0; k < pt::knobs::Count; ++k)
        if (const float v = newHeap->params.getRawParameterValue (PIGTrackerAudioProcessor::knobParamId (l, k))->load(); std::abs (v - pt::knobs::all()[(size_t) k].normal) >= .01f && l == 0)
            std::cout << pt::knobs::all()[(size_t) k].name << " is " << v << ", should be " << pt::knobs::all()[(size_t) k].normal << std::endl;
    for (int l = 0; l < 8; ++l) if (newHeap->lane (l).drum != nullptr || newHeap->lane (l).sample == nullptr || newHeap->lane (l).name != oldHeap->lane (l).name) std::cout << "lane " << l + 1 << " differs" << std::endl;
    for (int l = 0; l < pt::kMaxLanes; ++l) for (int k = 0; k < pt::knobs::Count; ++k)
        same = same && std::abs (newHeap->params.getRawParameterValue (PIGTrackerAudioProcessor::knobParamId (l, k))->load() - pt::knobs::all()[(size_t) k].normal) < .01f;
    for (int r = 0; r < 64; ++r) for (int l = 0; l < 8; ++l) same = same && newHeap->pattern().at (r, l).note == oldHeap->pattern().at (r, l).note;
    for (int l = 0; l < 8; ++l) same = same && newHeap->lane (l).drum == nullptr && newHeap->lane (l).sample != nullptr && newHeap->lane (l).name == oldHeap->lane (l).name;
    same = same && newHeap->pattern().at (3, 2).note == 64 && std::abs (newHeap->params.getParameter ("lane2_vol")->getValue() - .4f) < .01f;
    std::cout << (ok && same ? "PASS" : "FAIL") << "  a project from before the drum engine opens as it was" << std::endl;
    return ok && same ? 0 : 1;
}
