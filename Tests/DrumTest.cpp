// Plays drums with the plugin's engine and writes the hits as raw floats, for
// research/recipe/live_check.py to compare with the lab. Also times it.
// Usage: DrumTest <drum file> <out.f32> <sample rate> <job> <job> ...
// A job: strength,note,seed,parts[,knob=value...]   Each hit is 1.2 s long, or as many seconds as DRUM_SECONDS says.
#include <JuceHeader.h>
#include "../Source/DrumFile.h"
#include <chrono>

static void set (pt::drum::Knobs& k, const juce::String& n, double v)
{
    const std::map<juce::String, double*> d { { "tune", &k.tune }, { "size", &k.size }, { "ring", &k.ring }, { "bend", &k.bend }, { "beater", &k.beater }, { "noise", &k.noise }, { "tone", &k.tone },
        { "dynamics", &k.dynamics }, { "variation", &k.variation }, { "clip", &k.clip }, { "crunch", &k.crunch }, { "wires", &k.wires }, { "decay", &k.decay }, { "gate", &k.gate }, { "release", &k.release },
        { "rattle", &k.rattle }, { "choke", &k.choke }, { "crack", &k.crack }, { "slide", &k.slide }, { "click", &k.click }, { "range", &k.range } };
    if (n == "square") k.square = (int) v; else if (n == "follow") k.follow = v > .5; else if (n == "sampler") k.sampler = v > .5; else *d.at (n) = v;
}

int main (int argc, char** argv)
{
    auto drum = pt::drumfile::read (juce::File (argv[1]));
    if (drum == nullptr) { std::cerr << "not a drum: " << argv[1] << "\n"; return 1; }
    const double fs = std::atof (argv[3]);
    auto t0 = std::chrono::steady_clock::now();
    auto ms = [&t0] { return 1e3 * std::chrono::duration<double> (std::chrono::steady_clock::now() - t0).count(); };
    auto bank = pt::drum::NoiseBank::get (fs); pt::drum::ClickMaker::get(); pt::drum::Finish::warmUp();
    const double ready = ms();
    juce::FileOutputStream out { juce::File (argv[2]) }; out.setPosition (0); out.truncate();
    auto v = std::make_unique<pt::drum::Voice>();
    double begin = 0, play = 0, worst = 0; const char* len = std::getenv ("DRUM_SECONDS"); const int n = (int) ((len != nullptr ? std::atof (len) : 1.2) * fs);
    std::vector<float> y ((size_t) n);
    for (int a = 4; a < argc; ++a)
    {
        const auto p = juce::StringArray::fromTokens (argv[a], ",", "");
        pt::drum::Knobs k; if (! drum->snare) { k.choke = 0; k.crack = 0; }
        for (int i = 4; i < p.size(); ++i) set (k, p[i].upToFirstOccurrenceOf ("=", false, false), p[i].fromFirstOccurrenceOf ("=", false, false).getDoubleValue());
        std::fill (y.begin(), y.end(), 0.0f);
        t0 = std::chrono::steady_clock::now();
        v->start (drum->recipe, k, p[0].getDoubleValue(), p[1].getDoubleValue(), (uint64_t) p[2].getLargeIntValue(), *bank, 0, 0, p[3].getIntValue());
        const double s = ms(); begin += s; worst = std::max (worst, s);
        t0 = std::chrono::steady_clock::now();
        for (int i = 0; i < n && v->active; i += 64) v->render (y.data() + i, nullptr, std::min (64, n - i), 1.0f, 1.0f);
        play += ms();
        out.write (y.data(), y.size() * sizeof (float));
    }
    const int jobs = argc - 4;
    std::cout << drum->name << ": getting ready " << juce::String (ready, 0) << " ms; starting a hit " << juce::String (1e3 * begin / jobs, 0) << " us (worst " << juce::String (1e3 * worst, 0)
              << "), playing it " << juce::String (play / jobs / 12.0, 2) << " % of one core\n";
}
