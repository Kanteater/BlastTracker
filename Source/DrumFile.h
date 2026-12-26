#pragma once

// A drum as a file (.blastdrum): the recipe's numbers as JSON, no audio.
// Written by research/recipe/export.py, and by "Save drum as..." in the plugin.

#include <JuceHeader.h>
#include "DrumEngine.h"

namespace pt
{
struct DrumData
{
    drum::Recipe recipe;
    juce::String name;
    juce::String text;                  // the file as it was, saved with the project
    juce::NamedValueSet start;          // knob settings the drum starts with
    juce::File file;
    bool snare = false;
    juce::String kind;                  // kick, snare, tom, closed hat or open hat
};

namespace drumfile
{
constexpr const char* kExtension = ".blastdrum";

inline bool isDrum (const juce::File& f) { return f.hasFileExtension ("blastdrum"); }

// Where the drums are: the user's folder if it's there, else Music/BlastTracker Drums.
// (BLASTTRACKER_DRUMS is for the tests, so they never write into the user's folder.)
inline juce::File folder()
{
    using F = juce::File;
    if (const auto test = juce::SystemStats::getEnvironmentVariable ("BLASTTRACKER_DRUMS", {}); test.isNotEmpty()) return F (test);
    const auto dev = F::getSpecialLocation (F::userHomeDirectory).getChildFile ("dev/BlastTracker Drums");
    return dev.isDirectory() ? dev : F::getSpecialLocation (F::userMusicDirectory).getChildFile ("BlastTracker Drums");
}

// Folders inside the drum folder are how drums are sorted. They are plain folders, so Finder can sort them too.
inline juce::Array<juce::File> folders (const juce::File& in)
{
    auto f = in.findChildFiles (juce::File::findDirectories | juce::File::ignoreHiddenFiles, false);
    f.sort();
    return f;
}

inline juce::Array<juce::File> in (const juce::File& f)          // right in this folder
{
    auto d = f.findChildFiles (juce::File::findFiles | juce::File::ignoreHiddenFiles, false, juce::String ("*") + kExtension);
    d.sort();
    return d;
}

constexpr int kDepth = 4;          // folders in folders; also the end of a link that leads back to itself

inline juce::Array<juce::File> all (const juce::File& f, int depth = 0)
{
    juce::Array<juce::File> d;
    if (depth < kDepth) for (const auto& sub : folders (f)) d.addArray (all (sub, depth + 1));
    d.addArray (in (f));
    return d;
}

// Where a drum is now. If it was moved to another folder in Finder, it's found there by its name.
inline juce::File find (const juce::File& f)
{
    if (f == juce::File() || f.existsAsFile()) return f;
    juce::File found;
    for (const auto& d : all (folder()))
        if (d.getFileName() == f.getFileName()) { if (found != juce::File()) return {}; found = d; }          // two of them: can't tell which
    return found;
}

// A new drum goes to Kicks, Snares, Toms or Hats if there is such a folder.
inline juce::File folderFor (const juce::String& kind)
{
    const auto f = folder().getChildFile (kind.contains ("snare") ? "Snares" : kind.contains ("hat") ? "Hats" : kind.contains ("tom") ? "Toms" : "Kicks");
    return f.isDirectory() ? f : folder();
}

inline double number (const juce::var& v, double lo, double hi, double other = 0)
{
    const double d = v.isVoid() ? other : (double) v;
    return std::isfinite (d) ? juce::jlimit (lo, hi, d) : other;
}

template <typename A> void fill (const juce::var& v, A& a, int count, double lo = -400, double hi = 400)
{
    const int n = juce::jmin (count, v.size());
    for (int i = 0; i < count; ++i) a[(size_t) i] = (typename A::value_type) (n == 0 ? 0.0 : number (v[juce::jmin (i, n - 1)], lo, hi));          // too short: the last value goes on
}

inline void rows (const juce::var& v, std::array<drum::Row, drum::kBands>& a)
{
    if (v.size() == drum::kBands) for (int b = 0; b < drum::kBands; ++b) fill (v[b], a[(size_t) b], drum::kKnots);
}

inline void table (const juce::var& v, drum::Table& t)
{
    for (int f = 0; f < drum::kFreqs && f < v.size(); ++f) fill (v[f], t[(size_t) f], drum::kMoments);
}

// nullptr if the text isn't a drum.
inline std::unique_ptr<DrumData> read (const juce::String& text, const juce::File& file = {})
{
    using namespace drum;
    const auto j = juce::JSON::parse (text);
    if (j["format"].toString() != "BlastTracker drum" || (int) j["version"] > 3) return nullptr;
    const auto tones = j["tones"], noise = j["noise"], bend = j["bend"], how = j["behaviour"], wires = j["wires"], click = j["click"], fin = j["finish"], loud = j["loudness"];
    if (noise.size() != kBands || loud["db"].size() != kDrives) return nullptr;

    auto d = std::make_unique<DrumData>();
    auto& r = d->recipe;
    d->name = j["name"].toString(); d->text = text; d->file = file;
    d->kind = j["kind"].toString();
    r.snare = d->snare = d->kind == "snare";
    r.at = number (j["at"], 1, 100, 80); r.stretch = number (j["stretch"], 1, 1000, 1); r.dur = number (j["dur"], .01, 60, .8);
    r.nk = juce::jlimit (3, kKnots, (int) j["knots"]);
    for (int i = 0; i < juce::jmin (kMaxTones, tones.size()); ++i)
    {
        const auto t = tones[i];
        Recipe::Tone q;
        q.f = number (t["f"], 1, 22050, 100); q.d = number (t["d"], 0, 1.0e5, 10);
        q.c0 = number (t["c"][0], -100, 100); q.c1 = number (t["c"][1], -100, 100);
        q.share = number (t["share"], 0, 1, 1); q.group = juce::jlimit (0, kMaxTones - 1, (int) t["group"]);
        fill (t["g"], q.g, kKnots);
        r.groups = juce::jmax (r.groups, q.group + 1);
        r.tones.push_back (q);
    }
    rows (noise, r.e);
    r.tau = number (j["tau"], 1.0e-6, 1, .001); r.push0 = number (j["push"][0], -100, 100); r.push1 = number (j["push"][1], -100, 100);
    r.lB = number (bend["lB"], -50, 20, -10); r.lk = number (bend["lk"], -20, 12, 3);
    if (bend["b"].size() > 0) fill (bend["b"], r.b, kKnots);
    table (how["slope"], r.slope);
    r.free = number (how["free"], 0, 12, r.snare ? 2.5 : 0); r.drop = number (how["drop"], 0, .3, .04); r.curve = number (how["curve"], 0, 100); r.tail = number (how["tail"], 5, 1000, 120); r.main = number (how["main"], 0, 22050);
    for (int p = 0; p < kPatterns && p < how["vary"].size(); ++p) table (how["vary"][p], r.vary[(size_t) p]);
    if (const auto hat = j["notes"]; hat.isObject())
    {
        const auto f = hat["f"], dd = hat["d"], db = hat["db"], ph = hat["phase"];
        for (int i = 0; i < juce::jmin (kMaxNotes, f.size(), dd.size(), juce::jmin (db.size(), ph.size())); ++i)
            r.notes.push_back ({ number (f[i], 1, 22050, 1000), number (dd[i], .05, 1.0e5, 10), number (db[i], -400, 40, -400), number (ph[i], -10, 10) });
        for (auto& n : r.notes) { n.d2 = n.d; n.db2 = n.db; }
        rows (hat["lift"], r.lift);
        r.droop = number (hat["droop"], -1000, 0); r.noteSpread = number (hat["spread"], 0, 12, 2); r.noteTurn = number (hat["turn"], 0, 1, .25);
        if (const auto soft = hat["soft"]; soft.isObject() && soft["d"].size() >= (int) r.notes.size() && soft["db"].size() >= (int) r.notes.size() && soft["noise"].size() == kBands)
        {
            r.twoHits = true;
            r.soft.at = juce::jmin (number (soft["at"], 0, 100, 20), r.at - 5.0); r.soft.droop = number (soft["droop"], -1000, 0);
            for (size_t i = 0; i < r.notes.size(); ++i) { r.notes[i].d2 = number (soft["d"][(int) i], .05, 1.0e5, 10); r.notes[i].db2 = number (soft["db"][(int) i], -400, 40, -400); }
            rows (soft["noise"], r.soft.e); rows (soft["lift"], r.soft.lift);
        }
    }
    if (wires.isObject())
    {
        r.wires = true;
        r.on = number (wires["on"], 0, 1, .01); r.f0 = number (wires["f0"], 10, 5000, 190); r.half = number (wires["half"], 1, 5000, 95);
        r.depth = number (wires["depth"], 0, 1); r.phase = number (wires["phase"], -10, 10);
        rows (wires["crack"], r.crack); rows (wires["wire"], r.wire);
    }
    if (click.isObject())
    {
        r.click = true;
        r.clickAt = number (click["at"], 0, .1); fill (click["db"], r.clickDb, kClickBands); rows (click["bed"], r.bed);
    }
    if (fin.isObject()) { r.top = number (fin["top"], 0, 10); r.rate = number (fin["rate"], 0, 96000); r.bits = number (fin["bits"], 0, 24); }
    for (int i = 0; i < kDrives; ++i) fill (loud["db"][i], r.loud[(size_t) i], kStrengths);
    r.refLoud = (float) number (loud["full"], -100, 40);
    if (auto* s = j["start"].getDynamicObject()) d->start = s->getProperties();
    r.prepare();
    return d;
}

inline std::unique_ptr<DrumData> read (const juce::File& file)
{
    if (! isDrum (file) || file.getSize() >= 4 * 1024 * 1024) return nullptr;
    auto d = read (file.loadFileAsString(), file);
    if (d != nullptr) d->name = file.getFileNameWithoutExtension();          // it may have been renamed in Finder
    return d;
}

// The same drum with another name and other starting settings.
inline juce::String withSettings (const DrumData& d, const juce::String& name, const juce::NamedValueSet& start)
{
    auto j = juce::JSON::parse (d.text);
    if (auto* o = j.getDynamicObject())
    {
        o->setProperty ("name", name);
        auto* s = new juce::DynamicObject();
        for (const auto& v : start) s->setProperty (v.name, v.value);
        o->setProperty ("start", juce::var (s));
    }
    return juce::JSON::toString (j, true);
}
} // namespace drumfile
} // namespace pt
