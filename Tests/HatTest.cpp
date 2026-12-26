// Open hats in the plugin: making one from a sample, playing it, choking it with a closed one, the knobs, the project.
// Tests/run_hat_test.sh <sample, or song.it:4> <a kick, which is no hat>      (writes its drums to $BLASTTRACKER_DRUMS, not to the user's folder)
#include <CoreFoundation/CoreFoundation.h>
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }
static void messages (double seconds) { CFRunLoopRunInMode (kCFRunLoopDefaultMode, seconds, false); }
static double now() { return juce::Time::getMillisecondCounterHiRes() / 1000.0; }
struct Host : juce::AudioPlayHead
{
    double ppq = 0; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override { PositionInfo p; p.setBpm (120.0); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p; }
};
using Sound = std::vector<float>;
static double dB (const Sound& v, double fs, double a, double b) { double e = 1e-14; const int i = (int) (a * fs), j = std::min ((int) (b * fs), (int) v.size()); for (int k = i; k < j; ++k) e += (double) v[(size_t) k] * v[(size_t) k]; return 10 * std::log10 (e / std::max (1, j - i)); }

int main (int argc, char** argv)
{
    using S = pt::DrumMaker::State; namespace K = pt::knobs;
    juce::ScopedJuceInitialiser_GUI init;
    if (argc < 3) { std::cout << "needs a hat and a kick sample" << std::endl; return 1; }
    const auto drums = pt::drumfile::folder(); drums.createDirectory(); const auto hats = drums.getChildFile ("Hats"); hats.createDirectory();
    check (juce::SystemStats::getEnvironmentVariable ("BLASTTRACKER_DRUMS", {}).isNotEmpty() && pt::DrumMaker::available(), "drums go to a test folder, and the lab is there");
    if (failures) return failures;
    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap; Host h; p.setPlayHead (&h);
    p.setPlayConfigDetails (0, 2, 48000, 512); p.prepareToPlay (48000, 512); p.params.getParameter ("sync")->setValueNotifyingHost (1.0f);
    std::unique_ptr<juce::AudioProcessorEditor> ed (p.createEditor()); juce::String message; p.onMakerMessage = [&] (const juce::String& t) { message = t; };
    auto picture = [&] (const char* name) { messages (.3); ed->resized(); auto f = drums.getSiblingFile (name); f.deleteFile(); juce::FileOutputStream os (f); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f), os); };
    auto load = [&p] (int l, const juce::String& t) { return t.containsIgnoreCase (".it:") ? p.loadLaneTrackerSample (l, juce::File (t.upToLastOccurrenceOf (":", false, false)), t.fromLastOccurrenceOf (":", false, false).getIntValue()) : p.loadLaneSample (l, juce::File (t)); };

    // Make one, and see what happens to something that is no hat
    check (load (4, argv[1]) && load (5, argv[2]), "samples load"); const auto name = p.lane (4).name;
    p.selectedLane = 4; p.panelOpen = p.panelMore = true; ++p.songVersion; picture ("hat_ready.png");
    const double t0 = now(); check (p.makeLaneDrum (4, pt::DrumMaker::OpenHat, 80).isEmpty() && p.makeLaneDrum (5, pt::DrumMaker::OpenHat, 80).isEmpty(), "both are taken on");
    while (now() - t0 < 90 && (p.makerState (4).what == S::Working || p.makerState (4).what == S::Waiting || p.makerState (5).what == S::Working || p.makerState (5).what == S::Waiting)) messages (.1);
    messages (.5); std::cout << "      two took " << juce::String (now() - t0, 0) << " s; " << message << std::endl;
    const auto* d = p.lane (4).drum.get();
    check (d != nullptr && d->recipe.rings() && d->kind == "open hat" && ! d->snare && d->file.getParentDirectory() == hats && p.lane (4).name == name, "the hat is on its lane and in Hats: " + p.lane (4).name + (d != nullptr ? ", " + juce::String (d->recipe.notes.size()) + " notes" : juce::String()));
    check (p.makerState (5).what == S::Failed || p.lane (5).drum != nullptr, "a kick made as a hat does no harm: " + (p.lane (5).drum != nullptr ? juce::String ("it became a drum") : p.makerState (5).text));
    if (d == nullptr) return ++failures;
    ++p.songVersion; picture ("hat_done.png");

    // Playing it
    juce::AudioBuffer<float> b; juce::MidiBuffer m;
    auto put = [&p] (int r, int l, int v) { p.editCell (r, l, [=] (pt::Cell& c) { c.note = 60; c.instrument = (uint8_t) (l + 1); c.volume = (int8_t) v; }); };
    auto clear = [&p] { for (int r = 0; r < pt::kMaxRows; ++r) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (r, l, [] (pt::Cell& c) { c.clear(); }); };
    auto song = [&] (double sec, int block = 512, double fs = 48000) { Sound o; b.setSize (2, block); h.playing = false; h.ppq = 0; p.prepareToPlay (fs, block); for (int i = 0; i < 20; ++i) { b.clear(); p.processBlock (b, m); } h.playing = true;          // from silence: a hat rings on for many seconds, far under hearing
        for (int64_t at = 0; at < (int64_t) (sec * fs); at += block) { h.ppq = (double) at / fs * 2.0; b.clear(); p.processBlock (b, m); for (int i = 0; i < block; ++i) o.push_back (b.getSample (0, i)); } h.playing = false; b.clear(); p.processBlock (b, m); return o; };
    auto knob = [&p] (int k, float v) { auto* q = p.params.getParameter (PIGTrackerAudioProcessor::knobParamId (4, k)); q->setValueNotifyingHost (q->convertTo0to1 (v)); };
    auto reset = [&] { p.resetLaneDrum (4); };
    check (p.loadLaneDrum (4, juce::File (argv[3])), "a drum with a long ring loads"); clear(); put (0, 4, 64);
    const auto hit = song (3); bool fine = true; for (float v : hit) fine = fine && std::isfinite (v);
    check (fine && dB (hit, 48000, 0, .1) > -45 && dB (hit, 48000, 1, 1.2) > -70, "it plays and rings: " + juce::String (dB (hit, 48000, 0, .1), 1) + " dB, after 1 s " + juce::String (dB (hit, 48000, 1, 1.2), 1));
    check (song (3) == hit, "the same on every play");
    { const auto small = song (3, 64); double e = 0, s = 0; for (size_t i = 0; i < hit.size(); ++i) { e += std::pow (hit[i] - small[i], 2); s += hit[i] * hit[i]; } check (e < s * 1e-8, "the same with small blocks"); }
    put (0, 4, 20); const auto soft = song (3); check (dB (soft, 48000, 0, .1) < dB (hit, 48000, 0, .1) - 8, "softer when hit softer: " + juce::String (dB (soft, 48000, 0, .1) - dB (hit, 48000, 0, .1), 1) + " dB"); put (0, 4, 64);

    // A closed hat on the lane before stops it
    { put (2, 3, 1); const auto choked = song (3); put (2, 3, 0); p.editCell (2, 3, [] (pt::Cell& c) { c.clear(); }); check (dB (choked, 48000, .6, .9) < dB (hit, 48000, .6, .9) - 20, "a closed hat chokes it: " + juce::String (dB (choked, 48000, .6, .9) - dB (hit, 48000, .6, .9), 0) + " dB"); }

    // The knobs
    auto change = [&] (int k, float v) { knob (k, v); auto o = song (3); reset(); return o; };
    check (song (3) == hit, "reset brings the drum back");
    { const auto o = change (K::Ring, 40); check (dB (o, 48000, 1, 1.3) < dB (hit, 48000, 1, 1.3) - 5 && std::abs (dB (o, 48000, 0, .012) - dB (hit, 48000, 0, .012)) < 1.5, "Ring down: shorter, same attack"); }
    { const auto o = change (K::Ring, 250); check (dB (o, 48000, 2, 2.5) > dB (hit, 48000, 2, 2.5) + 3, "Ring up: longer"); }
    { const auto o = change (K::Tone, -30); check (dB (o, 48000, .1, .3) < dB (hit, 48000, .1, .3) - 3, "Tone off: only the noise is left"); }
    { auto top = [] (const Sound& v) { Sound o; for (size_t i = 1; i < v.size(); ++i) o.push_back (v[i] - v[i - 1]); return dB (o, 48000, .02, .4) - dB (v, 48000, .02, .4); };          // how bright
      const double was = top (hit), felt = top (change (K::Beater, -80)), hard = top (change (K::Beater, 80)), lower = top (change (K::Tune, -7)); check (felt < was - 1 && hard > was && lower < was - 1, "Beater and Tune change the brightness: " + juce::String (was, 1) + ", soft " + juce::String (felt, 1) + ", hard " + juce::String (hard, 1) + ", tuned down " + juce::String (lower, 1)); }
    { put (4, 4, 64); const auto two = song (1.2); knob (K::Variation, 0); const auto even = song (1.2); reset(); auto differ = [&] (const Sound& v) { double e = 0, s = 0; const size_t n = 9600, at = 24000; for (size_t i = 0; i < n; ++i) { e += std::pow (v[i] - v[i + at], 2); s += v[i] * v[i]; } return 10 * std::log10 (e / s); };
      check (differ (two) > differ (even) + 2, "two hits differ, less with Variation at 0: " + juce::String (differ (two), 1) + " and " + juce::String (differ (even), 1) + " dB"); p.editCell (4, 4, [] (pt::Cell& c) { c.clear(); }); }
    { bool ok = true; juce::Random r (3); for (int i = 0; i < 25; ++i) { for (int k = 0; k < K::Count; ++k) p.params.getParameter (PIGTrackerAudioProcessor::knobParamId (4, k))->setValueNotifyingHost (r.nextInt (4) == 0 ? (float) r.nextInt (2) : r.nextFloat()); float most = 0; for (float v : song (.6)) { ok = ok && std::isfinite (v); most = juce::jmax (most, std::abs (v)); } ok = ok && most < 60; } reset(); check (ok, "25 times every knob anywhere: no broken numbers"); }
    for (double fs : { 44100.0, 96000.0 }) { p.prepareToPlay (fs, 512); const auto o = song (1.5, 512, fs); check (std::abs (dB (o, fs, 0, .3) - dB (hit, 48000, 0, .3)) < 1.0 && std::abs (dB (o, fs, 1, 1.4) - dB (hit, 48000, 1, 1.4)) < 1.5, "as loud at " + juce::String (fs, 0) + " Hz"); }
    p.prepareToPlay (48000, 512); { const auto o = song (3); double e = 0, q = 0; size_t at = 0; while (at < o.size() && o[at] == hit[at]) ++at; for (size_t i = 0; i < o.size(); ++i) { e += std::pow (o[i] - hit[i], 2); q += hit[i] * hit[i]; } check (e < q * 1e-10, "and back at 48000 the same again (first difference at " + juce::String (at) + ", " + juce::String (10 * std::log10 (e / q + 1e-20), 0) + " dB)"); }

    // The project
    { juce::MemoryBlock mb; p.getStateInformation (mb); auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize()); check (q->lane (4).drum != nullptr && q->lane (4).drum->recipe.notes.size() == p.lane (4).drum->recipe.notes.size() && q->lane (4).drum->kind == "open hat", "the project keeps it"); }
    { const auto f = hats.getChildFile ("Saved hat.blastdrum"); knob (K::Ring, 60); check (p.saveLaneDrum (4, f) && p.loadLaneDrum (4, f) && p.lane (4).drum->recipe.rings() && std::abs ((float) p.lane (4).drum->start["ring"] - 60) < .5f, "it can be saved with its knobs"); }
    // From a hard and a soft hit
    if (argc >= 6)
    {
        const juce::File hard (argv[4]), quiet (argv[5]); const auto silent = drums.getSiblingFile ("Silence.wav"); silent.deleteFile();
        { juce::AudioBuffer<float> none (1, 20000); none.clear(); std::unique_ptr<juce::OutputStream> os (silent.createOutputStream().release()); juce::WavAudioFormat f; auto w = f.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (44100).withNumChannels (1).withBitsPerSample (16)); w->writeFromAudioSampleBuffer (none, 0, 20000); }
        auto wait = [&] { const double t = now(); while (now() - t < 90 && (p.makerState (6).what == S::Working || p.makerState (6).what == S::Waiting)) messages (.1); messages (.5); return now() - t; };
        p.loadLaneSample (6, hard); p.selectedLane = 6; ++p.songVersion; picture ("two_empty.png");
        check (p.softSample (6) == nullptr && ! p.setSoftSample (6, drums.getSiblingFile ("nothing.wav")) && p.setSoftSample (6, silent) && p.makeLaneDrum (6, pt::DrumMaker::OpenHat, 90, 20).isEmpty(), "a silent soft hit is taken on"); wait();
        check (p.makerState (6).what == S::Failed && p.makerState (6).text.containsIgnoreCase ("soft"), "and refused with a reason: " + p.makerState (6).text); ++p.songVersion; picture ("two_failed.png");
        check (p.setSoftSample (6, quiet), "a soft hit loads"); const int at = p.likelySoftStrength (6, 90); check (at >= 0 && at <= 30, "its strength is guessed: " + juce::String (at) + " %"); ++p.songVersion; picture ("two_ready.png");
        check (p.makeLaneDrum (6, pt::DrumMaker::OpenHat, 90, at).isEmpty(), "the pair is taken on"); const double took = wait(); const auto* two = p.lane (6).drum.get();
        check (two != nullptr && two->recipe.twoHits && std::abs (two->recipe.soft.at - at) < .5, "it becomes a drum with two hits (" + juce::String (took, 0) + " s), " + p.makerState (6).text);
        if (two != nullptr)
        {
            auto level = [] (const Sound& v, double a, double q, double f0, double f1) { double e = 1e-14; const int i = (int) (a * 48000), n = (int) (q * 48000); for (double f = f0; f < f1; f += 25) { double c = 0, s = 0; for (int k = 0; k < n; k += 1) { const double w = .5 - .5 * std::cos (6.283185307 * k / n), x = 6.283185307 * f * k / 48000; c += w * v[(size_t) (i + k)] * std::cos (x); s += w * v[(size_t) (i + k)] * std::sin (x); } e += c * c + s * s; } return 10 * std::log10 (e); };
            auto hiss = [&] (const Sound& v) { return level (v, .03, .1, 5000, 10000) - level (v, .03, .1, 500, 3000); };
            auto at64 = [&] (int v) { clear(); put (0, 6, v); return song (1.5); };
            auto knob6 = [&p] (int k, float v) { auto* q = p.params.getParameter (PIGTrackerAudioProcessor::knobParamId (6, k)); q->setValueNotifyingHost (q->convertTo0to1 (v)); };
            const auto loud = at64 (64), mid = at64 (32), low = at64 (5); check (song (1.5) == low, "the same on every play");
            check (hiss (mid) < hiss (loud) - 2 && hiss (low) < hiss (mid) - 2, "the hiss dies down on softer hits: " + juce::String (hiss (loud), 1) + ", " + juce::String (hiss (mid), 1) + ", " + juce::String (hiss (low), 1) + " dB against the ringing");
            knob6 (K::Dynamics, 0); const auto flat = at64 (5); p.resetLaneDrum (6); check (std::abs (hiss (flat) - hiss (loud)) < 2, "Dynamics at 0: the tone of the hard hit at any strength: " + juce::String (hiss (flat), 1));
            juce::MemoryBlock mb; p.getStateInformation (mb); auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize()); check (q->lane (6).drum != nullptr && q->lane (6).drum->recipe.twoHits, "the project keeps it");
            const auto f = hats.getChildFile ("Saved pair.blastdrum"); check (p.saveLaneDrum (6, f) && p.loadLaneDrum (6, f) && p.lane (6).drum->recipe.twoHits, "it can be saved and loaded");
            p.loadLaneSample (6, hard); check (p.softSample (6) == nullptr, "another sample on the lane: the soft hit goes");
        }
    }
    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
