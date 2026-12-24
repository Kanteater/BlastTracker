// Makes real drums from real samples through the plugin, exactly as a click on "Make a drum" does. Takes a few minutes.
// Tests/run_make_test.sh <kick.wav> <snare.wav>      (writes its drums to $BLASTTRACKER_DRUMS, not to the user's folder)
#include <CoreFoundation/CoreFoundation.h>
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }
static void messages (double seconds) { CFRunLoopRunInMode (kCFRunLoopDefaultMode, seconds, false); }
static double now() { return juce::Time::getMillisecondCounterHiRes() / 1000.0; }

int main (int argc, char** argv)
{
    using S = pt::DrumMaker::State;
    juce::ScopedJuceInitialiser_GUI init;
    if (argc < 3) { std::cout << "needs a kick and a snare sample" << std::endl; return 1; }
    const juce::File kick (argv[1]), snare (argv[2]);
    const auto drums = pt::drumfile::folder(); drums.createDirectory();
    const auto jobs = pt::DrumMaker::lab().getSiblingFile ("out/recipe/made/jobs");
    check (pt::DrumMaker::available(), "the lab is there");
    check (juce::SystemStats::getEnvironmentVariable ("BLASTTRACKER_DRUMS", {}).isNotEmpty(), "drums go to a test folder");
    if (failures) return failures;

    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap;
    p.setPlayConfigDetails (0, 2, 48000, 512); p.prepareToPlay (48000, 512);
    std::unique_ptr<juce::AudioProcessorEditor> ed (p.createEditor());
    juce::String message; p.onMakerMessage = [&] (const juce::String& t) { message = t; };
    auto picture = [&] (const char* name) { messages (.3); ed->resized(); auto img = ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f); auto f = drums.getSiblingFile (name); f.deleteFile();
                                            juce::FileOutputStream os (f); juce::PNGImageFormat().writeImageToStream (img, os); };
    const int before = drums.getNumberOfChildFiles (juce::File::findFiles);

    // A file that can't be used, and one that is silent
    juce::AudioBuffer<float> none (1, 20000); none.clear();
    const auto silent = drums.getSiblingFile ("Silence.wav"); silent.deleteFile();
    { std::unique_ptr<juce::OutputStream> os (silent.createOutputStream().release()); juce::WavAudioFormat f; auto w = f.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (44100).withNumChannels (1).withBitsPerSample (16)); w->writeFromAudioSampleBuffer (none, 0, 20000); }
    p.loadLaneSample (5, silent); check (p.makeLaneDrum (5, 0, 80).isEmpty(), "a silent sample is taken on");
    for (double t = now(); now() - t < 30 && p.makerState (5).what != S::Failed;) messages (.1);
    check (p.makerState (5).what == S::Failed, "and refused with a reason: " + p.makerState (5).text);
    p.selectedLane = 5; ++p.songVersion; picture ("make_failed.png");

    // Three in a row: the kick, one that is stopped while it runs, one that is stopped while it waits, and the snare
    check (p.loadLaneSample (0, kick) && p.loadLaneSample (1, snare) && p.loadLaneSample (2, kick), "samples load");
    p.selectedLane = 0; ++p.songVersion; picture ("make_ready.png");
    p.makeLaneDrum (2, 1, 80); p.makeLaneDrum (3, 0, 80); p.makeLaneDrum (0, 0, 80); p.makeLaneDrum (1, 2, 80);
    messages (.5);
    check (p.makerState (2).what == S::Working && p.makerState (3).what == S::Waiting && p.makerState (1).what == S::Waiting && p.makerState (6).what == S::Idle, "one works, the others wait: " + p.makerState (1).text);
    p.cancelLaneDrum (3); check (p.makerState (3).what == S::Idle, "a waiting one can be taken back");
    for (double t = now(); now() - t < 8;) messages (.1);
    const double stopAt = now(); p.cancelLaneDrum (2);
    for (; now() - stopAt < 10 && p.makerState (0).what != S::Working;) messages (.05);
    check (p.makerState (0).what == S::Working && p.makerState (2).what == S::Idle, "a running one stops (" + juce::String (now() - stopAt, 1) + " s) and the next starts");

    // The audio keeps running meanwhile
    juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m; float shown = 0; double worst = 0; bool backwards = false, pictured = false; const double t0 = now(); double first = 0;
    p.params.getParameter ("sync")->setValueNotifyingHost (0); p.params.getParameter ("play")->setValueNotifyingHost (1);
    while (now() - t0 < 1500 && (p.makerState (0).what != S::Idle || p.makerState (1).what != S::Idle))
    {
        const auto t = now(); p.processBlock (b, m); worst = juce::jmax (worst, now() - t);
        const auto s = p.makerState (0);
        if (s.what == S::Failed || p.makerState (1).what == S::Failed) break;
        if (s.what == S::Working) { backwards = backwards || s.progress < shown; shown = s.progress; if (s.progress > .4f && ! pictured) { pictured = true; picture ("make_working.png"); } }
        else if (first == 0) { first = now() - t0; std::cout << "      the kick took " << juce::String (first, 0) << " s" << std::endl; }
        messages (.02);
    }
    std::cout << "      the snare took " << juce::String (now() - t0 - first, 0) << " s; the longest audio block " << juce::String (1000 * worst, 2) << " ms of 10.67" << std::endl;
    for (int l : { 0, 1 }) if (p.makerState (l).what == S::Failed) std::cout << "      lane " << l + 1 << ": " << p.makerState (l).text << std::endl;
    messages (.5);
    check (! backwards && pictured, "progress only goes forward");
    check (p.lane (0).drum != nullptr && p.lane (0).name == kick.getFileNameWithoutExtension() && ! p.lane (0).drum->snare, "the kick is on its lane: " + p.lane (0).name);
    check (p.lane (1).drum != nullptr && p.lane (1).drum->snare && p.lane (1).drum->recipe.wires, "the snare is on its lane, with wires: " + p.lane (1).name);
    check (message.contains ("ready on lane 2"), "message: " + message);
    check (drums.getNumberOfChildFiles (juce::File::findFiles) == before + 2, "two new files, nothing from the stopped ones");

    // Drum against sample
    if (p.lane (0).drum != nullptr)
    {
        p.params.getParameter ("play")->setValueNotifyingHost (0);
        auto listen = [&] { std::vector<float> o; for (int i = 0; i < 40; ++i) p.processBlock (b, m); p.hitLane (0, 64); for (int i = 0; i < 60; ++i) { p.processBlock (b, m); for (int k = 0; k < 512; ++k) o.push_back (b.getSample (0, k)); } return o; };
        auto peak = [] (const std::vector<float>& v) { float t = 0; for (float x : v) t = juce::jmax (t, std::abs (x)); return t; };
        const auto drum = listen(); p.compareLane (0, true); const auto name = p.lane (0).name; const auto s1 = listen(), s2 = listen(); p.selectedLane = 0; ++p.songVersion; picture ("make_compare.png"); p.compareLane (0, false); const auto again = listen();
        check (s1 == s2 && drum != s1 && peak (s1) > .05f && peak (drum) > .05f && peak (again) > .05f && p.lane (0).playingDrum() != nullptr, "switching between drum and sample (peaks " + juce::String (peak (drum), 2) + " and " + juce::String (peak (s1), 2) + ", sample is called " + name + ")");
        picture ("make_done.png");
    }

    // Taking the plugin away in the middle of a job
    p.makeLaneDrum (0, 0, 80); for (double t = now(); now() - t < 6;) messages (.1);
    ed.reset(); const double end = now(); heap.reset();
    check (now() - end < 5, "removing the plugin stops the work (" + juce::String (now() - end, 1) + " s)");
    int left = 0; for (auto& d : jobs.findChildFiles (juce::File::findDirectories, false)) if (! d.getChildFile ("status.json").loadFileAsString().contains ("error")) ++left;
    check (left == 0, "no work folders left behind, apart from failed ones");
    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
