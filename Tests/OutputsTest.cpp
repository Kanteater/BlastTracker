// Lanes on outputs of their own. Build: see Tests/run_outputs_test.sh [a .blastdrum for lane 1]
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }

struct Host : juce::AudioPlayHead
{
    double ppq = 0; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override { PositionInfo p; p.setBpm (150); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p; }
};

// The song from the top, all channels the plugin has now
static juce::AudioBuffer<float> play (PIGTrackerAudioProcessor& p, int total = 96000)
{
    p.setRateAndBufferSizeDetails (48000, 1024); p.prepareToPlay (48000, 1024);
    Host h; p.setPlayHead (&h); juce::MidiBuffer m; const int ch = p.getTotalNumOutputChannels();
    juce::AudioBuffer<float> all (ch, total), b (ch, 1024); all.clear();
    b.setSize (ch, 64, false, false, true); p.processBlock (b, m); h.playing = true;
    juce::Random r (3);
    for (int done = 0; done < total;)
    {
        const int n = juce::jmin (total - done, 1 + r.nextInt (1024)); b.setSize (ch, n, false, false, true);
        for (int c = 0; c < ch; ++c) juce::FloatVectorOperations::fill (b.getWritePointer (c), 9.0f, n);          // rubbish the plugin must clear
        p.processBlock (b, m);
        for (int c = 0; c < ch; ++c) all.copyFrom (c, done, b, c, 0, n);
        done += n; h.ppq = done * 150.0 / 60.0 / 48000.0;
    }
    p.setPlayHead (nullptr);
    return all;
}
static float top (const juce::AudioBuffer<float>& b, int bus) { return juce::jmax (b.getMagnitude (bus * 2, 0, b.getNumSamples()), b.getMagnitude (bus * 2 + 1, 0, b.getNumSamples())); }
static float apart (const juce::AudioBuffer<float>& a, const juce::AudioBuffer<float>& b)          // everything added up again: the biggest difference
{
    float d = 0;
    for (int side = 0; side < 2; ++side)
        for (int i = 0; i < a.getNumSamples(); ++i)
        {
            float x = 0, y = 0;
            for (int c = side; c < a.getNumChannels(); c += 2) x += a.getSample (c, i);
            for (int c = side; c < b.getNumChannels(); c += 2) y += b.getSample (c, i);
            d = juce::jmax (d, std::abs (x - y));
        }
    return d;
}

int main (int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI init;
    auto make = [&]
    {
        auto p = std::make_unique<PIGTrackerAudioProcessor>();
        if (argc > 1) p->loadLaneDrum (0, juce::File (argv[1]));
        p->changePattern ([&] (pt::Pattern& q)
        {
            for (int l = 0; l < 8; ++l) for (int row = l % 4; row < q.rows; row += 4 + l) { auto& c = q.at (row, l); c.note = pt::kDefaultNote; c.instrument = (uint8_t) (l + 1); c.volume = (int8_t) (30 + 4 * l); }
        });
        p->params.getParameter (PIGTrackerAudioProcessor::laneParamId (2, "pan"))->setValueNotifyingHost (0.9f);
        p->params.getParameter ("master")->setValueNotifyingHost (0.7f);
        return p;
    };
    auto heap = make(); auto& p = *heap;
    if (argc > 1) check (p.lane (0).playingDrum() != nullptr, "lane 1 plays a drum from the engine");
    check (p.getBusCount (false) == 9 && p.getTotalNumOutputChannels() == 18 && p.hasLaneOutputs(), "Main and eight stereo outputs");
    check (p.getBus (false, 0)->getName() == "Output" && p.getBus (false, 3)->getName() == "Out 3", "they have names");

    const auto together = play (p);
    bool quiet = true; for (int o = 1; o <= 8; ++o) quiet = quiet && top (together, o) == 0.0f;
    check (top (together, 0) > 0.05f && quiet, "at first everything is on Main and the others are silent");

    p.separateOutputs (true);
    const auto split = play (p);
    bool each = true; for (int o = 1; o <= 8; ++o) each = each && top (split, o) > 0.001f;
    check (top (split, 0) == 0.0f && each, "separated: Main is silent and every output has sound");
    check (apart (together, split) < 1.0e-5f, "added up again it's the same as before: " + juce::String (apart (together, split), 8));

    // Each output holds its own lane and nothing else
    bool right = true;
    for (int l = 0; l < 8; ++l)
    {
        auto q = make(); q->separateOutputs (true);
        q->changePattern ([l] (pt::Pattern& t) { for (int row = 0; row < t.rows; ++row) t.at (row, l).clear(); });
        const auto a = play (*q);
        for (int o = 1; o <= 8; ++o) right = right && (o == l + 1 ? top (a, o) == 0.0f : top (a, o) > 0.001f);
    }
    check (right, "take a lane's notes out and only its own output goes silent");
    check (split.getMagnitude (2 * 3 + 1, 0, 96000) > 3.0f * split.getMagnitude (2 * 3, 0, 96000), "pan works on an output of its own");

    // Two lanes on one output, the rest on Main
    p.separateOutputs (false); p.setLaneOutput (3, 5); p.setLaneOutput (4, 5);
    const auto shared = play (p); bool others = true;
    for (int o = 1; o <= 8; ++o) if (o != 5) others = others && top (shared, o) == 0.0f;
    check (top (shared, 5) > 0.001f && top (shared, 0) > 0.05f && others && apart (together, shared) < 1.0e-5f, "two lanes share an output, the rest stay on Main");
    p.setLaneOutput (3, 99); p.setLaneOutput (4, -5); p.setLaneOutput (77, 1);
    check (p.lane (3).output == 8 && p.lane (4).output == 0, "impossible outputs are brought into range");

    // Saved with the project; older projects are on Main
    p.separateOutputs (false); p.setLaneOutput (1, 7);
    juce::MemoryBlock saved; p.getStateInformation (saved);
    auto q = make(); q->separateOutputs (true); q->setStateInformation (saved.getData(), (int) saved.getSize());
    check (q->lane (1).output == 7 && q->lane (0).output == 0 && q->lane (7).output == 0, "saved with the project");
    if (auto xml = juce::AudioProcessor::getXmlFromBinary (saved.getData(), (int) saved.getSize()))
    {
        auto root = juce::ValueTree::fromXml (*xml);
        for (auto t : root.getChildWithName ("Lanes")) t.removeProperty ("output", nullptr);
        juce::MemoryBlock old; juce::AudioProcessor::copyXmlToBinary (*root.createXml(), old);
        q->separateOutputs (true); q->setStateInformation (old.getData(), (int) old.getSize());
    }
    check (q->lane (0).output == 0 && q->lane (1).output == 0 && q->lane (7).output == 0, "a project from before has everything on Main");

    // What a host may switch on and off
    auto layout = p.getBusesLayout();
    for (int o = 1; o <= 8; ++o) if (o != 2) layout.outputBuses.getReference (o) = juce::AudioChannelSet::disabled();
    check (p.setBusesLayout (layout) && p.getTotalNumOutputChannels() == 4, "the host can switch outputs off");
    p.separateOutputs (true);
    check (p.outputReady (2) && ! p.outputReady (3), "the plugin knows which ones are on");
    const auto some = play (p);
    check (top (some, 1) > 0.001f && top (some, 0) > 0.05f && apart (together, some) < 1.0e-5f, "a lane whose output is off plays through Main, nothing goes missing");
    for (int o = 1; o <= 8; ++o) layout.outputBuses.getReference (o) = juce::AudioChannelSet::mono();
    check (! p.checkBusesLayoutSupported (layout), "mono extra outputs are refused");
    p.setPlayConfigDetails (0, 2, 48000, 1024);
    check (p.getTotalNumOutputChannels() == 2 && apart (together, play (p)) < 1.0e-5f, "a plain stereo host gets everything");
    p.setPlayConfigDetails (0, 1, 48000, 1024);
    const auto mono = play (p); float d = 0;
    for (int i = 0; i < 96000; ++i) d = juce::jmax (d, std::abs (mono.getSample (0, i) - 0.5f * (together.getSample (0, i) + together.getSample (1, i))));
    check (mono.getNumChannels() == 1 && mono.getMagnitude (0, 96000) > 0.03f, "a mono host too (from the middle: " + juce::String (d, 6) + ")");

    // The window, for a look
    auto w = make(); w->separateOutputs (true); w->setLaneOutput (2, 0);
    std::unique_ptr<juce::AudioProcessorEditor> ed (w->createEditor()); ed->setSize (1180, ed->getHeight());
    const auto png = juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp")).getChildFile ("outputs.png"); png.deleteFile();
    { juce::FileOutputStream os (png); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds()), os); }
    ed->setSize (1040, ed->getHeight());
    const auto small = png.getSiblingFile ("outputs_small.png"); small.deleteFile();
    { juce::FileOutputStream os (small); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds().removeFromTop (120)), os); }
    check (png.getSize() > 1000, "the window draws");
    ed.reset();

    std::cout << (failures == 0 ? "ALL PASSED" : juce::String (failures) + " FAILED") << std::endl;
    return failures;
}
