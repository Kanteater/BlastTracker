// A tom, made through the plugin from a sample. A few minutes.
// Tests/run_tom_test.sh <tom sample, or song.it:3>      (writes its drum to $BLASTTRACKER_DRUMS, not to the user's folder)
#include <CoreFoundation/CoreFoundation.h>
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }
static void messages (double seconds) { CFRunLoopRunInMode (kCFRunLoopDefaultMode, seconds, false); }
static double now() { return juce::Time::getMillisecondCounterHiRes() / 1000.0; }
using Sound = std::vector<float>;
struct Host : juce::AudioPlayHead
{
    double ppq = 0; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override { PositionInfo i; i.setBpm (120.0); i.setPpqPosition (ppq); i.setIsPlaying (playing); return i; }
};
static double dB (const Sound& s, double a, double b) { double e = 0; const size_t i = (size_t) (a * 48000), j = std::min ((size_t) (b * 48000), s.size()); for (size_t k = i; k < j; ++k) e += s[k] * s[k]; return 10 * std::log10 (e / (double) (j - i) + 1e-14); }

int main (int argc, char** argv)
{
    using M = pt::DrumMaker; using S = M::State; namespace K = pt::knobs;
    juce::ScopedJuceInitialiser_GUI init;
    if (argc < 2) { std::cout << "needs a tom sample" << std::endl; return 1; }
    const auto drums = pt::drumfile::folder(); drums.createDirectory(); const auto toms = drums.getChildFile ("Toms"); toms.createDirectory();
    check (juce::SystemStats::getEnvironmentVariable ("BLASTTRACKER_DRUMS", {}).isNotEmpty() && M::available(), "drums go to a test folder, and the lab is there");
    if (failures) return failures;
    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap; Host h; p.setPlayHead (&h);
    p.setPlayConfigDetails (0, 2, 48000, 512); p.prepareToPlay (48000, 512); p.params.getParameter ("sync")->setValueNotifyingHost (1.0f);
    std::unique_ptr<juce::AudioProcessorEditor> ed (p.createEditor()); juce::String message; p.onMakerMessage = [&] (const juce::String& t) { message = t; };

    // Every kind has its place in the menu, and a sample's name picks the likely one
    check (juce::String (M::kinds()[M::Snare].id) == "snare" && juce::String (M::kinds()[M::Tom].id) == "tom" && juce::String (M::kinds()[M::ClosedHat].id) == "closed hat" && juce::String (M::kinds()[M::OpenHat].id) == "open hat" && ! M::isHat (M::Tom), "the kinds are where the code expects them");
    std::function<juce::ComboBox* (juce::Component&)> menu = [&] (juce::Component& c) -> juce::ComboBox*
    {
        for (auto* k : c.getChildren()) { if (auto* b = dynamic_cast<juce::ComboBox*> (k); b != nullptr && b->getItemText (M::Tom) == "Tom") return b; if (auto* f = menu (*k)) return f; }
        return nullptr;
    };
    auto* kind = menu (*ed); check (kind != nullptr, "tom is in the menu"); if (kind == nullptr) return ++failures;
    const auto temp = drums.getSiblingFile ("tom_names"); temp.createDirectory(); p.panelOpen = true;
    for (auto [name, want] : std::initializer_list<std::pair<const char*, int>> { { "Floor Tom 2", M::Tom }, { "TomHi", M::Tom }, { "LTom", M::Tom }, { "MIDTOM", M::Tom }, { "00024_TOM_HI_f", M::Tom }, { "Hi Tom", M::Tom }, { "Conga", M::Tom },
                                                                                  { "Phantom Kick", 0 }, { "Custom 3", 0 }, { "BOTTOM", 0 }, { "Atomic", 0 }, { "Automatic", 0 }, { "Closed Hat 01", M::ClosedHat }, { "Open Hat", M::OpenHat }, { "Snare 2", M::Snare }, { "Kick", 0 } })
    {
        juce::AudioBuffer<float> x (1, 4000); for (int i = 0; i < 4000; ++i) x.setSample (0, i, (float) std::exp (-i / 500.0) * (float) std::sin (i * 1.7));
        const auto f = temp.getChildFile (juce::String (name) + ".wav"); f.deleteFile();
        { std::unique_ptr<juce::OutputStream> os (f.createOutputStream().release()); juce::WavAudioFormat w; auto o = w.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (44100).withNumChannels (1).withBitsPerSample (16)); o->writeFromAudioSampleBuffer (x, 0, 4000); }
        p.selectedLane = 6; p.loadLaneSample (6, f); ++p.songVersion; messages (.12);
        check (kind->getSelectedId() - 1 == want, juce::String (name) + " -> " + kind->getText());
    }

    // Make one
    const juce::String t (argv[1]);
    check (t.containsIgnoreCase (".it:") ? p.loadLaneTrackerSample (2, juce::File (t.upToLastOccurrenceOf (":", false, false)), t.fromLastOccurrenceOf (":", false, false).getIntValue()) : p.loadLaneSample (2, juce::File (t)), "the sample loads");
    const double t0 = now(); check (p.makeLaneDrum (2, M::Tom, 80).isEmpty(), "it is taken on");
    while (now() - t0 < 900 && (p.makerState (2).what == S::Working || p.makerState (2).what == S::Waiting)) messages (.1);
    messages (.5); std::cout << "      it took " << juce::String (now() - t0, 0) << " s; " << message << p.makerState (2).text << std::endl;
    const auto* d = p.lane (2).drum.get(); check (d != nullptr && d->kind == "tom" && ! d->snare && ! d->recipe.rings() && ! d->recipe.wires && d->recipe.free > 0 && d->recipe.drop > .04 && d->recipe.curve > 0 && d->recipe.main > 30 && d->file.getParentDirectory() == toms, "the tom is on its lane and in Toms, with a tom's behaviour");
    if (d == nullptr) return ++failures;
    p.selectedLane = 2; p.panelMore = true; ++p.songVersion; messages (.3); ed->resized();
    { auto f = drums.getSiblingFile ("tom_done.png"); f.deleteFile(); juce::FileOutputStream os (f); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f), os); }

    // Play it
    juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m;
    auto put = [&p] (int r, int v) { p.editCell (r, 2, [=] (pt::Cell& c) { c.note = 60; c.instrument = 3; c.volume = (int8_t) v; }); };
    for (int r = 0; r < pt::kMaxRows; ++r) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (r, l, [] (pt::Cell& c) { c.clear(); });
    auto song = [&] (double sec) { Sound o; h.playing = false; h.ppq = 0; p.prepareToPlay (48000, 512); h.playing = true; for (int at = 0; at < (int) (sec * 48000); at += 512) { h.ppq = at / 48000.0 * 2.0; b.clear(); p.processBlock (b, m); for (int i = 0; i < 512; ++i) o.push_back (b.getSample (0, i)); } h.playing = false; b.clear(); p.processBlock (b, m); return o; };
    put (0, 64); put (4, 64); const auto two = song (.95); bool fine = true; for (float v : two) fine = fine && std::isfinite (v);
    check (fine && dB (two, 0, .05) > -45 && dB (two, 0, .05) - dB (two, .4, .49) > 3, "it sounds and fades: " + juce::String (dB (two, 0, .05), 1) + " dB, after .4 s " + juce::String (dB (two, .4, .49), 1));
    check (song (.95) == two, "the same on every play");
    double e = 0, s = 0; for (int i = 0; i < 4800; ++i) { e += std::pow (two[(size_t) i] - two[(size_t) (i + 24000)], 2); s += std::pow (two[(size_t) i], 2); }
    check (e > .001 * s && e < .5 * s && std::abs (dB (two, 0, .05) - dB (two, .5, .55)) < 2, "the next hit is a little different, about as loud (" + juce::String (100 * e / s, 1) + " % different)");
    put (0, 16); put (4, 0); const auto soft = song (.95); check (dB (soft, 0, .05) < dB (two, 0, .05) - 8, "softer when hit softer: " + juce::String (dB (soft, 0, .05) - dB (two, 0, .05), 1) + " dB");
    {
        // a soft hit loses its stick click: less above 2 kHz, loudness taken out
        auto high = [] (Sound v) { float a = 0, b2 = 0; const float c = 1.0f - std::exp (-2.0f * 3.14159265f * 2000.0f / 48000.0f); for (auto& q : v) { a += c * (q - a); const float h1 = q - a; b2 += c * (h1 - b2); q = h1 - b2; } return v; };
        const double lost = (dB (high (two), 0, .03) - dB (two, 0, .03)) - (dB (high (soft), 0, .03) - dB (soft, 0, .03)); check (lost > 3, "and duller: " + juce::String (lost, 1) + " dB less click");
    }
    { juce::MemoryBlock mb; p.getStateInformation (mb); auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize()); check (q->lane (2).drum != nullptr && q->lane (2).drum->kind == "tom" && q->lane (2).drum->recipe.curve > 0, "it is in the saved project"); }
    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
