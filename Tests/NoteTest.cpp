// Notes at exact times, notes that share a cell, and undo. Build: see Tests/run_note_test.sh
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }

struct Host : juce::AudioPlayHead
{
    double ppq = 0, bpm = 120; bool playing = false;
    juce::Optional<PositionInfo> getPosition() const override { PositionInfo p; p.setBpm (bpm); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p; }
};

// Plays lane 1 (a single click) from the top and returns the frames it is heard at.
static std::vector<int> play (PIGTrackerAudioProcessor& p, int total, juce::Random& r, double bpm = 120, bool song = false)
{
    Host h; h.bpm = bpm; p.setPlayHead (&h);
    p.params.getParameter ("songMode")->setValueNotifyingHost (song ? 1.0f : 0.0f);
    juce::AudioBuffer<float> b (2, 2048); juce::MidiBuffer m; std::vector<int> v;
    b.setSize (2, 64, false, false, true); p.processBlock (b, m); h.playing = true;
    for (int done = 0; done < total;)
    {
        const int n = juce::jmin (total - done, 1 + r.nextInt (1500)); b.setSize (2, n, false, false, true); p.processBlock (b, m);
        for (int i = 0; i < n; ++i) if (std::abs (b.getSample (0, i)) > 1.0e-3f) v.push_back (done + i);
        done += n; h.ppq = done * bpm / 60.0 / 48000.0;
    }
    p.setPlayHead (nullptr);
    return v;
}
static juce::String list (const std::vector<int>& v) { juce::String s; for (int x : v) s << x << " "; return s; }
static pt::Cell hit (int vol = 64) { pt::Cell c; c.note = 60; c.instrument = 1; c.volume = (int8_t) vol; return c; }

int main (int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI init;
    const auto dir = juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp"));
    const auto wav = dir.getChildFile ("note_click.wav"); wav.deleteFile();
    {
        juce::AudioBuffer<float> b (1, 64); b.clear(); b.setSample (0, 0, 1.0f);
        std::unique_ptr<juce::OutputStream> os (wav.createOutputStream().release()); juce::WavAudioFormat f;
        auto w = f.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (48000).withNumChannels (1).withBitsPerSample (32));
        w->writeFromAudioSampleBuffer (b, 0, 64);
    }
    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap;
    p.setPlayConfigDetails (0, 2, 48000, 2048); p.prepareToPlay (48000, 2048); p.loadLaneSample (0, wav);
    juce::Random r (5);
    auto empty = [&] (int rows) { p.changePattern ([rows] (pt::Pattern& q) { q = pt::Pattern(); q.rows = rows; }); };

    // A row is 6000 frames at 120 BPM.
    empty (16);
    p.changePattern ([] (pt::Pattern& q) { q.put (0, 0, hit(), 6); q.put (0, 3.94, hit(), 6); q.put (0, 8.25, hit(), 6); q.put (0, 15.9, hit(), 6); });
    check (p.pattern().at (4, 0).percent() == -6 && p.pattern().at (8, 0).percent() == 25 && p.pattern().at (15, 0).percent() == 90, "a note belongs to its nearest row: 6 % early, 25 % late, the end of the last row");
    auto got = play (p, 2 * 96000, r);
    check (got == std::vector<int> ({ 0, 23640, 49500, 95400, 96000, 119640, 145500, 191400 }), "off-grid notes play on their exact frame, round after round: " + list (got));

    // Two notes in a cell
    empty (16);
    p.changePattern ([] (pt::Pattern& q) { q.put (0, 4.3, hit (20), 6); q.put (0, 4.0, hit (64), 6); q.put (0, 3.7, hit (30), 6); });
    check (p.pattern().notesAt (4, 0) == 3 && p.pattern().at (4, 0).volume == 64, "three notes in one cell: the one on the row is shown");
    got = play (p, 96000, r); check (got == std::vector<int> ({ 22200, 24000, 25800 }), "all three play: " + list (got));
    p.editCell (4, 0, [] (pt::Cell& c) { c.note = 65; });
    check (p.pattern().notesAt (4, 0) == 3 && p.pattern().at (4, 0).note == 65 && p.pattern().at (4, 0).volume == 64, "typing over a marked cell only changes the shown note");
    p.editCell (4, 0, [] (pt::Cell& c) { c.clear(); });
    check (p.pattern().notesAt (4, 0) == 2 && p.pattern().at (4, 0).hasHit(), "clearing it shows the next one");
    const float kept = p.pattern().at (4, 0).nudge;
    p.editCell (4, 0, [] (pt::Cell& c) { c.note = 70; }); check (p.pattern().at (4, 0).nudge == kept && kept != 0, "typing over a note keeps its timing");
    p.editCell (4, 0, [] (pt::Cell& c) { c.clear(); }); p.editCell (4, 0, [] (pt::Cell& c) { c.clear(); });
    check (p.pattern() == [] { pt::Pattern q; q.rows = 16; return q; }(), "clearing all three leaves nothing behind");

    // A cut at the very time of a hit comes first, so the hit is heard.
    empty (16);
    p.changePattern ([] (pt::Pattern& q) { auto off = pt::Cell(); off.note = pt::kNoteOff; q.put (0, 0, hit(), 6); q.put (0, 2, hit(), 6); q.put (0, 2, off, 6); });
    check (p.pattern().events (6).size() == 3 && play (p, 96000, r) == std::vector<int> ({ 0, 12000 }), "an end right at the next hit doesn't swallow it");

    // Inserting and deleting rows, and pattern length
    empty (16);
    p.changePattern ([] (pt::Pattern& q) { q.put (0, 5.2, hit(), 6); q.put (0, 5.0, hit(), 6); q.put (0, 15.94, hit(), 6); q.put (1, 5.2, hit(), 6); });
    p.insertRow (2, 0); check (p.pattern().notesAt (6, 0) == 2 && p.pattern().notesAt (5, 1) == 1 && p.pattern().events (6, 0).size() == 2, "inserting a row moves shared notes along, on this lane only");
    p.undo(); p.deleteRow (2, 0); check (p.pattern().notesAt (4, 0) == 2 && p.pattern().at (15, 0).percent() == -6 && p.pattern().events (6, 0).size() == 3, "deleting a row too, and the last note finds its nearest row");
    p.undo(); p.setPatternRows (32); check (p.pattern().at (16, 0).percent() == -6 && ! p.pattern().at (15, 0).hasNote(), "a longer pattern: the late note at the end becomes an early one");

    // Changing the grid keeps every note at its time
    {
        double worst = 0; bool all = true, backSame = true;
        for (int round = 0; round < 200; ++round)
        {
            empty (48);
            p.changePattern ([&r] (pt::Pattern& q) { for (int i = 0; i < 40; ++i) { auto c = hit (1 + r.nextInt (64)); q.put (r.nextInt (3), r.nextInt (4) == 0 ? r.nextFloat() * 47.9 : r.nextInt (48), c, 6); } });
            const auto before = p.pattern();
            auto beats = [] (const pt::Pattern& q) { std::vector<std::tuple<int, double, int>> v; for (auto& e : q.events (6)) v.emplace_back (e.lane, e.time / q.rowsPerBeat, e.cell.volume); std::sort (v.begin(), v.end()); return v; };
            const auto a = beats (before);
            for (int rpb : { 3, 8, 7, 1, 12, 2 })
            {
                p.setRowsPerBeat (rpb); const auto b = beats (p.pattern()); if (a.size() != b.size()) { all = false; continue; }
                for (size_t i = 0; i < a.size(); ++i) worst = juce::jmax (worst, std::abs (std::get<1> (a[i]) - std::get<1> (b[i])));
            }
            p.setRowsPerBeat (4); backSame = backSame && p.pattern() == before;
        }
        check (all, "changing the grid loses no notes (200 patterns, 6 grids)");
        check (worst < 1.0e-4, "and every one keeps its time: worst " + juce::String (worst * 500.0, 5) + " ms at 120 BPM");
        check (backSame, "back on the first grid the pattern is exactly the same");
    }

    // Undo and redo over thousands of random edits
    {
        auto same = [] (const pt::Song& a, const pt::Song& b) { return a.order == b.order && a.patterns == b.patterns; };
        juce::MemoryBlock mb; p.getStateInformation (mb); p.setStateInformation (mb.getData(), (int) mb.getSize());
        check (! p.canUndo() && ! p.canRedo(), "a project that was just opened has nothing to undo");
        std::vector<pt::Song> states { p.song() }; bool ok = true, valid = true; int steps = 0;
        for (int i = 0; i < 300; ++i)
        {
            const int row = r.nextInt (p.pattern().rows), lane = r.nextInt (8); const double t = r.nextFloat() * p.pattern().rows;
            switch (r.nextInt (12))
            {
                case 0: p.insertRow (row, lane); break;
                case 1: p.deleteRow (row, lane); break;
                case 2: p.setRowsPerBeat (1 + r.nextInt (8)); break;
                case 3: p.setPatternRows (8 + r.nextInt (80)); break;
                case 4: if (p.song().patterns.size() < 6) p.newPattern(); break;
                case 5: if (p.song().patterns.size() < 6) p.clonePattern(); break;
                case 6: p.insertOrder (0); break;
                case 7: p.setOrderPattern (0, r.nextInt (6)); break;
                case 8: p.setEditPattern (r.nextInt (6)); break;
                case 9: p.beginGesture(); for (int k = 0; k < 5; ++k) p.editCell (row, lane, [k] (pt::Cell& c) { c.note = 60; c.volume = (int8_t) (10 + k); }); p.endGesture(); break;
                default: p.changePattern ([&] (pt::Pattern& q) { q.put (lane, t, hit (r.nextInt (65)), 6); });
            }
            for (auto& q : p.song().patterns)
            {
                valid = valid && std::is_sorted (q.extras.begin(), q.extras.end(), pt::Pattern::before);
                for (auto& e : q.extras) if (e.row < q.rows) valid = valid && q.at (e.row, e.lane).hasNote();
            }
            if (! same (p.song(), states.back())) states.push_back (p.song());
        }
        for (size_t i = states.size() - 1; i-- > 0;) { ok = ok && p.undo() && same (p.song(), states[i]); ++steps; }
        check (ok && ! p.canUndo(), "undo goes back through all " + juce::String (steps) + " steps, one at a time, and one drag is one step");
        for (size_t i = 1; i < states.size(); ++i) ok = ok && p.redo() && same (p.song(), states[i]);
        check (ok && ! p.canRedo(), "redo brings them all back");
        {
            p.editCell (3, 2, [] (pt::Cell& c) { c = hit (30); }); const auto before = p.song(); int n = 0;
            p.beginGesture(); for (int v : { 31, 40, 30 }) p.editCell (3, 2, [v] (pt::Cell& c) { c.volume = (int8_t) v; }); p.endGesture();
            p.undo(); for (auto& e : p.pattern().events (6, 2)) if (e.row == 3 && e.cell.volume == 30 && e.cell.note == 60) ++n;
            check (! same (p.song(), before) || n == 0, "a drag that ends where it began is no step"); p.redo();
        }
        check (valid, "extra notes stay in order and never hide behind an empty cell");
        p.undo(); p.changePattern ([] (pt::Pattern& q) { q.put (0, 1.23, hit (11), 6); }); check (! p.canRedo(), "a new edit after undo ends the redo");
        p.getStateInformation (mb); auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize());
        bool saved = q->song().patterns.size() == p.song().patterns.size();
        for (size_t i = 0; saved && i < q->song().patterns.size(); ++i)
        {
            const auto a = p.song().patterns[i].events (6), b = q->song().patterns[i].events (6); saved = a.size() == b.size();
            for (size_t k = 0; saved && k < a.size(); ++k) saved = a[k].cell == b[k].cell && a[k].lane == b[k].lane && a[k].time == b[k].time;
        }
        check (saved, "saving and opening keeps every note exactly");
    }

    // Random off-grid patterns, random tempo and block sizes: every note once, on its frame
    {
        int wrong = 0, notes = 0;
        for (int round = 0; round < 60; ++round)
        {
            const double bpm = 60 + r.nextFloat() * 200; const int rows = 5 + r.nextInt (30); empty (rows); const int rpb = 1 + r.nextInt (8);
            p.changePattern ([&] (pt::Pattern& q) { q.rowsPerBeat = rpb; for (int i = 0; i < 12; ++i) q.put (0, r.nextFloat() * (rows - 0.01), hit(), 6); });
            const double perRow = 48000 * 60 / bpm / rpb; std::set<int> want; const int total = 200000;
            for (int k = 0; k * rows * perRow < total; ++k) for (auto& e : p.pattern().events (6)) { const int f = (int) std::lround ((k * rows + e.time) * perRow); if (f < total) want.insert (f); }
            const auto v = play (p, total, r, bpm); std::set<int> heard (v.begin(), v.end()); notes += (int) want.size();
            for (int f : want) if (! heard.count (f) && ! heard.count (f - 1) && ! heard.count (f + 1)) ++wrong;
            if (std::abs ((int) heard.size() - (int) want.size()) > 1) ++wrong;
        }
        check (wrong == 0, juce::String (notes) + " random off-grid notes at random tempos: " + juce::String (wrong) + " missing or doubled");
    }

    // A nudge keeps the hit's own variation: same drum hit, only earlier.
    {
        const auto drums = PIGTrackerAudioProcessor::drumFiles (pt::drumfile::folder());
        if (! drums.isEmpty())
        {
            auto one = [&] (double t) { empty (16); p.changePattern ([t] (pt::Pattern& q) { q.put (0, t, hit(), 6); });
                                        Host h; p.setPlayHead (&h); juce::AudioBuffer<float> b (2, 512); juce::MidiBuffer m; p.prepareToPlay (48000, 512); p.processBlock (b, m); h.playing = true; std::vector<float> v;
                                        for (int i = 0; i < 100; ++i) { p.processBlock (b, m); for (int k = 0; k < 512; ++k) v.push_back (b.getSample (0, k)); h.ppq += 512 / 24000.0; } p.setPlayHead (nullptr); return v; };
            p.loadLaneDrum (0, drums[0]); const auto a = one (4.0), b = one (3.9); double far = 0, loud = 0;
            for (int i = 0; i < 20000; ++i) { far = juce::jmax (far, (double) std::abs (a[(size_t) (24000 + i)] - b[(size_t) (23400 + i)])); loud = juce::jmax (loud, (double) std::abs (a[(size_t) (24000 + i)])); }
            check (loud > 0.05 && far < 1.0e-5, "nudging a drum hit changes its time, not its sound (difference " + juce::String (far, 7) + ")");
        }
    }
    // Tracker files, if any are given: every sample loads on a lane, plays, and comes back with the project.
    for (int a = 1; a < argc; ++a)
    {
        const juce::File f (juce::File::getCurrentWorkingDirectory().getChildFile (argv[a])); juce::String error;
        const auto list = PIGTrackerAudioProcessor::trackerSamples (f, error); int loaded = 0, heard = 0, back = 0, usable = 0;
        for (const auto& t : list)
        {
            if (t.problem.isNotEmpty()) continue;
            ++usable;
            if (! p.loadLaneTrackerSample (1, f, t.number)) continue;
            ++loaded;
            const auto& d = *p.lane (1).sample;
            if (d.name == t.name && std::abs (d.sampleRate - t.rate) < 1.0e-6 && d.buffer.getMagnitude (0, d.buffer.getNumSamples()) > 0) ++heard;
            if (usable > 8) continue;                                        // a few of them through a whole project
            juce::MemoryBlock mb; p.getStateInformation (mb); auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize());
            const auto& e = *q->lane (1).sample; bool same = e.number == t.number && e.file == f && e.buffer.getNumSamples() == d.buffer.getNumSamples();
            for (int i = 0; same && i < e.buffer.getNumSamples(); ++i) same = e.buffer.getSample (0, i) == d.buffer.getSample (0, i);
            if (same) ++back;
        }
        check (usable > 0 && loaded == usable && heard == usable && back == juce::jmin (8, usable), f.getFileName() + ": " + juce::String (loaded) + " of " + juce::String (usable) + " samples load, " + juce::String (back) + " checked through a saved project");
        for (size_t i = 0; i < juce::jmin ((size_t) 4, list.size()); ++i) std::cout << "      " << list[i].number << " " << list[i].name << ": " << list[i].rate << " Hz, " << juce::String (list[i].seconds, 2) << " s, " << list[i].hits << " hits" << std::endl;
    }
    { juce::String error; const auto bad = PIGTrackerAudioProcessor::trackerSamples (wav, error); check (bad.empty() && error.isNotEmpty(), "a file that isn't a tracker file is refused: " + error); }

    // Pictures of the three views with notes off the grid
    {
        auto v = std::make_unique<PIGTrackerAudioProcessor>(); v->setPlayConfigDetails (0, 2, 48000, 512); v->prepareToPlay (48000, 512);
        v->changePattern ([] (pt::Pattern& q)
        {
            auto h = [] (int lane, int vol, int note = 60) { auto c = hit (vol); c.instrument = (uint8_t) (lane + 1); c.note = (int16_t) note; return c; };
            for (double t : { 4.0, 12.0, 20.0 }) { q.remove ({ t, 1, q.at ((int) t, 1), (int) t, -1 }); q.put (1, t - 0.06, h (1, 60), 6); }
            q.put (1, 3.7, h (1, 25), 6); q.put (0, 8.4, h (0, 40), 6); q.put (0, 10.33, h (0, 50), 6); q.put (6, 14.0, h (6, 50, 63), 6); q.put (6, 15.12, h (6, 50, 58), 6);
            auto off = pt::Cell(); off.note = pt::kNoteOff; q.put (4, 16, h (4, 60), 6); q.put (4, 19, off, 6);
            q.at (22, 1) = h (1, 50); q.at (22, 1).setRetrig (2);
        });
        for (int mode = 0; mode < 3; ++mode)
        {
            v->viewMode = mode; v->barsVisible = v->rollBars = 2;
            std::unique_ptr<juce::AudioProcessorEditor> ed (v->createEditor());
            const auto f = dir.getChildFile (juce::StringArray { "note_step.png", "note_tracker.png", "note_roll.png" }[mode]); f.deleteFile();
            juce::FileOutputStream os (f); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f), os);
        }
    }

    std::cout << (failures == 0 ? "ALL PASSED" : juce::String (failures) + " FAILED") << std::endl;
    return failures;
}
