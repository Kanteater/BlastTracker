// Does a changed plugin still play old projects exactly as before?
//   same_sound make  <folder> [drum files...]   with the old version: writes random projects and what they sound like
//   same_sound check <folder>                   with the new version: opens them, plays them again and compares
// Build: see Tests/run_same_sound.sh
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"

struct Host : juce::AudioPlayHead
{
    double ppq = 0, bpm = 120; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override
    {
        PositionInfo p; p.setBpm (bpm); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p;
    }
};

static void makeSong (PIGTrackerAudioProcessor& p, juce::Random& r, const juce::StringArray& drums)
{
    const int patterns = 1 + r.nextInt (3);
    for (int i = 0; i < patterns; ++i)
    {
        if (i > 0) p.newPattern();
        for (int row = 0; row < pt::kMaxRows; ++row) for (int l = 0; l < pt::kMaxLanes; ++l) p.editCell (row, l, [] (pt::Cell& c) { c.clear(); });
        const int rpbs[] = { 2, 3, 4, 6, 8 };
        p.setRowsPerBeat (rpbs[r.nextInt (5)]);
        p.setPatternRows (8 + r.nextInt (40));
        for (int l = 0; l < p.numLanes(); ++l)
            for (int row = 0; row < p.pattern().rows; ++row)
            {
                const float x = r.nextFloat(), y = r.nextFloat(); const int a = r.nextInt (16), b = r.nextInt (16), v = r.nextInt (65), n = 48 + r.nextInt (25);
                p.editCell (row, l, [=] (pt::Cell& c)
                {
                    if (x < 0.22f)      { c.note = (int16_t) (y < 0.5f ? 60 : n); c.instrument = (uint8_t) (l + 1); if (y < 0.8f) c.volume = (int8_t) v; }
                    else if (x < 0.24f) c.note = pt::kNoteCut;
                    else if (x < 0.26f) c.note = pt::kNoteOff;
                    if (y < 0.12f) c.setDelay (a); else if (y < 0.3f) c.setRetrig (1 + b % 7, a);
                });
            }
        if (r.nextFloat() < 0.4f) p.setRowsPerBeat (rpbs[r.nextInt (5)]);
    }
    for (int i = 0; i < 4; ++i) { p.insertOrder (i); p.setOrderPattern (i, r.nextInt (patterns)); }
    p.setEditPattern (r.nextInt (patterns));
    for (int l = 0; l < 2 && l < drums.size(); ++l) p.loadLaneDrum (l, juce::File (drums[r.nextInt (drums.size())]));
}

// Three stretches: following the host from somewhere (with a jump), on its own clock, and as a song.
static std::vector<float> play (PIGTrackerAudioProcessor& p, int seed)
{
    juce::Random r (seed * 7 + 1); Host h; p.setPlayHead (&h); p.setPlayConfigDetails (0, 2, 48000, 1024); p.prepareToPlay (48000, 1024);
    h.bpm = 70 + r.nextInt (180) + r.nextFloat();
    std::vector<float> out; juce::AudioBuffer<float> b (2, 1024); juce::MidiBuffer m;
    auto set = [&p] (const char* id, float v) { p.params.getParameter (id)->setValueNotifyingHost (v); };
    for (int part = 0; part < 3; ++part)
    {
        set ("sync", part == 1 ? 0.0f : 1.0f); set ("songMode", part == 2 ? 1.0f : 0.0f); set ("play", 0.0f);
        h.playing = false; b.setSize (2, 64, false, false, true); p.processBlock (b, m);
        h.playing = true; h.ppq = part == 0 ? -1.0 + r.nextInt (9) * 0.5 : 0; set ("play", part == 1 ? 1.0f : 0.0f);
        for (int done = 0, i = 0; done < 48000 * 4; ++i)
        {
            const int n = 32 + r.nextInt (993); b.setSize (2, n, false, false, true); p.processBlock (b, m);
            for (int s = 0; s < n; ++s) { out.push_back (b.getSample (0, s)); out.push_back (b.getSample (1, s)); }
            done += n; h.ppq += n * h.bpm / 60.0 / 48000.0;
            if (part == 0 && i == 100) h.ppq = 2.0;          // the host loops back
        }
    }
    p.setPlayHead (nullptr);
    return out;
}

int main (int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI init;
    if (argc < 3) return 2;
    const juce::String what (argv[1]); const juce::File dir (juce::File::getCurrentWorkingDirectory().getChildFile (argv[2])); int bad = 0;
    juce::StringArray drums; for (int i = 3; i < argc; ++i) drums.add (argv[i]);
    dir.createDirectory();
    for (int seed = 0; seed < 16; ++seed)
    {
        auto p = std::make_unique<PIGTrackerAudioProcessor>();
        const auto project = dir.getChildFile ("project" + juce::String (seed) + ".bin"), sound = dir.getChildFile ("sound" + juce::String (seed) + ".f32");
        if (what == "make")
        {
            juce::Random r (seed); makeSong (*p, r, drums);
            juce::MemoryBlock mb; p->getStateInformation (mb); project.replaceWithData (mb.getData(), mb.getSize());
        }
        juce::MemoryBlock mb; project.loadFileAsData (mb);
        p = std::make_unique<PIGTrackerAudioProcessor>(); p->setStateInformation (mb.getData(), (int) mb.getSize());
        const auto x = play (*p, seed);
        if (what == "make") { sound.replaceWithData (x.data(), x.size() * sizeof (float)); std::cout << "made " << seed << std::endl; continue; }
        juce::MemoryBlock old; sound.loadFileAsData (old); const auto* o = static_cast<const float*> (old.getData()); const size_t n = old.getSize() / sizeof (float);
        double far = 0, loud = 0; size_t first = n; if (n != x.size()) far = 1;
        for (size_t i = 0; i < juce::jmin (n, x.size()); ++i) { const double d = std::abs (o[i] - x[i]); loud = juce::jmax (loud, (double) std::abs (o[i])); if (d > 1.0e-6 && first == n) first = i; far = juce::jmax (far, d); }
        const bool ok = far <= 1.0e-6 && loud > 0.05; if (! ok) ++bad;
        std::cout << (ok ? "PASS" : "FAIL") << "  project " << seed << ": largest difference " << far << ", loudest " << loud << (first < n ? ", from " + juce::String (first / 96000.0, 3) + " s" : juce::String()) << std::endl;
    }
    if (what != "make") std::cout << (bad == 0 ? "ALL PASSED" : juce::String (bad) + " FAILED") << std::endl;
    return bad == 0 ? 0 : 1;
}
