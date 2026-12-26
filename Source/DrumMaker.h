#pragma once

// Makes a drum from a sample: runs the lab's fitter (research/recipe/make.py) in the
// background, one sample after the other, and hands over the finished .blastdrum file.
// Only works on a computer that has the lab. The plugin never waits for it.

#include <JuceHeader.h>
#include "Sampler.h"

namespace pt
{
class DrumMaker : private juce::Thread, private juce::AsyncUpdater
{
public:
    // What the drum borrows from real ones: how its tone follows the strength, how hits differ.
    struct Kind { const char* id; const char* name; };
    static const std::array<Kind, 7>& kinds()
    {
        static const std::array<Kind, 7> k { { { "muffled kick", "Kick" }, { "open kick", "Kick, open" }, { "snare", "Snare" }, { "even snare", "Snare, crack stays" },
                                                 { "tom", "Tom" }, { "closed hat", "Closed hat" }, { "open hat", "Open hat, cymbal" } } };
        return k;
    }

    enum { Snare = 2, Tom = 4, ClosedHat = 5, OpenHat = 6 };          // places in the list
    static bool isHat (int kind) { return kind == OpenHat; }          // one that rings on, and can learn from a soft hit

    struct State
    {
        enum What { Idle, Waiting, Working, Failed } what = Idle;
        float progress = 0;
        int secondsLeft = -1;      // -1: can't tell yet
        juce::String text;
        bool operator== (const State& o) const { return what == o.what && progress == o.progress && secondsLeft == o.secondsLeft && text == o.text; }
    };

    struct Result { int lane = 0; juce::uint32 ticket = 0; juce::File drum; juce::String note; };

    DrumMaker() : juce::Thread ("Drum maker") {}
    ~DrumMaker() override { signalThreadShouldExit(); notify(); stopThread (8000); cancelPendingUpdate(); }

    std::function<void (const Result&)> onDone;      // on the message thread

    static juce::File lab()     { return home ("dev/PluginMakin2/PIGTracker/research/recipe"); }
    static juce::File python()  { return home ("dev/bp-venv/bin/python"); }
    static bool available()     { return lab().getChildFile ("make.py").existsAsFile() && python().existsAsFile() && home ("dev/modifier-venv/bin/python").existsAsFile(); }

    // ticket: comes back with the result, so the lane can tell whether it still wants it.
    // Returns what went wrong, or nothing.
    // soft: a soft hit of the same thing, struck at softStrength. Only open hats and cymbals learn from it.
    juce::String make (int lane, juce::uint32 ticket, const SampleData& sample, int kind, int strength, const SampleData* soft = nullptr, int softStrength = 20)
    {
        if (! available()) return "The drum maker isn't on this computer";
        Job j;
        j.lane = lane; j.ticket = ticket; j.kind = kinds()[(size_t) juce::jlimit (0, (int) kinds().size() - 1, kind)].id; j.strength = juce::jlimit (10, 100, strength);
        j.name = juce::File::createLegalFileName (sample.name).trim();
        if (j.name.isEmpty()) j.name = "Drum";
        j.folder = lab().getSiblingFile ("out").getChildFile ("recipe/made/jobs/" + juce::Uuid().toString());
        if (! j.folder.createDirectory()) return "Couldn't write to " + j.folder.getFullPathName();

        if (const auto e = keepCopy (sample, j.folder, "sample", j.sample); e.isNotEmpty()) return e;
        if (soft != nullptr && isHat (kind))
        {
            if (const auto e = keepCopy (*soft, j.folder, "soft", j.soft); e.isNotEmpty()) return e;
            j.softStrength = juce::jlimit (0, j.strength - 5, softStrength);
        }

        cancel (lane);
        {
            const juce::ScopedLock sl (lock);
            failed[(size_t) lane].clear();
            jobs.push_back (j);
        }
        if (! isThreadRunning()) startThread (juce::Thread::Priority::low);
        notify();
        return {};
    }

    void cancel (int lane)
    {
        const juce::ScopedLock sl (lock);
        failed[(size_t) lane].clear();
        for (size_t i = jobs.size(); i-- > 0;)
            if (jobs[i].lane == lane)
            {
                if (jobs[i].started) jobs[i].cancelled = true;       // the thread ends it
                else { jobs[i].folder.deleteRecursively(); jobs.erase (jobs.begin() + (std::ptrdiff_t) i); }
            }
    }

    State state (int lane) const
    {
        const juce::ScopedLock sl (lock);
        for (size_t i = 0; i < jobs.size(); ++i)
            if (jobs[i].lane == lane && ! jobs[i].cancelled)
                return jobs[i].started ? now : State { State::Waiting, 0, -1, "Waiting for lane " + juce::String (jobs[0].lane + 1) };
        if (failed[(size_t) lane].isNotEmpty()) return { State::Failed, 0, -1, failed[(size_t) lane] };
        return {};
    }

    bool busy() const { const juce::ScopedLock sl (lock); return ! jobs.empty(); }

private:
    struct Job
    {
        int lane = 0; juce::uint32 ticket = 0;
        juce::String kind, name, sample, soft; int strength = 80, softStrength = 20;      // sample, soft: a path, or path:3 for a sample of a tracker file
        juce::File folder;
        bool started = false, cancelled = false;
    };

    juce::CriticalSection lock;
    std::deque<Job> jobs;           // the first one is being worked on
    std::array<juce::String, kMaxLanes> failed;
    State now;
    std::vector<Result> results;

    // Its own copy, so the file can be moved or the lane changed meanwhile.
    static juce::String keepCopy (const SampleData& s, const juce::File& folder, const juce::String& name, juce::String& path)
    {
        if (s.file.existsAsFile())
        {
            const auto f = folder.getChildFile (name + s.file.getFileExtension());
            if (! s.file.copyFileTo (f)) return "Couldn't copy " + s.file.getFileName();
            path = f.getFullPathName() + (s.number > 0 ? ":" + juce::String (s.number) : juce::String());
            return {};
        }
        const auto f = folder.getChildFile (name + ".wav");
        std::unique_ptr<juce::OutputStream> os (f.createOutputStream().release());
        juce::WavAudioFormat wav;
        auto w = os == nullptr ? nullptr : wav.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (s.sampleRate)
                                                                        .withNumChannels (s.buffer.getNumChannels()).withBitsPerSample (32));
        if (w == nullptr || ! w->writeFromAudioSampleBuffer (s.buffer, 0, s.buffer.getNumSamples())) return "Couldn't write the sample";
        path = f.getFullPathName();
        return {};
    }

    static juce::File home (const char* path) { return juce::File::getSpecialLocation (juce::File::userHomeDirectory).getChildFile (path); }

    void run() override
    {
        while (! threadShouldExit())
        {
            Job job; bool any = false;
            {
                const juce::ScopedLock sl (lock);
                if (! jobs.empty()) { jobs.front().started = true; job = jobs.front(); any = true; now = { State::Working, 0, -1, "Starting" }; }
            }
            if (! any) { wait (-1); continue; }

            Result r { job.lane, job.ticket, {}, {} };
            const auto error = work (job, r);
            const bool failedNow = error.isNotEmpty();
            {
                const juce::ScopedLock sl (lock);
                const bool wanted = ! jobs.front().cancelled;
                jobs.pop_front();
                if (wanted && failedNow) failed[(size_t) job.lane] = error;
                if (r.drum != juce::File() && wanted) results.push_back (r);
            }
            if (! failedNow) job.folder.deleteRecursively();        // only its own copy of the sample and the progress file; a failed one stays for looking into
            triggerAsyncUpdate();
        }
    }

    bool stopWanted()
    {
        if (threadShouldExit()) return true;
        const juce::ScopedLock sl (lock);
        return jobs.front().cancelled;
    }

    // Runs one job to its end. Gives what went wrong, or nothing.
    juce::String work (const Job& job, Result& r)
    {
        const auto drums = drumfile::folderFor (job.kind);
        if (! drums.createDirectory()) return "Couldn't make the folder " + drums.getFullPathName();

        juce::StringArray args { python().getFullPathName(), lab().getChildFile ("make.py").getFullPathName(), job.sample, job.kind,
                                 juce::String (job.strength), job.name, drums.getFullPathName(), job.folder.getFullPathName() };
        if (job.soft.isNotEmpty()) { args.add (job.soft); args.add (juce::String (job.softStrength)); }
        juce::ChildProcess p;
        if (! p.start (args, 0)) return "Couldn't start the drum maker";

        const auto status = job.folder.getChildFile ("status.json");
        while (p.isRunning())
        {
            if (stopWanted())
            {
                job.folder.getChildFile ("cancel").create();        // it stops its helpers first, then itself
                for (int i = 0; i < 60 && p.isRunning(); ++i) juce::Thread::sleep (100);
                if (p.isRunning()) p.kill();
                return {};
            }
            const auto j = juce::JSON::parse (status.loadFileAsString());
            if (j.isObject())
            {
                const juce::ScopedLock sl (lock);
                now = { State::Working, (float) (double) j["progress"], j["left"].isVoid() ? -1 : (int) j["left"], j["text"].toString() };
            }
            wait (250);
        }

        const auto j = juce::JSON::parse (status.loadFileAsString());
        if (const auto e = j["error"].toString(); e.isNotEmpty()) return e;
        if (j["stopped"]) return {};
        const juce::File drum (j["done"].toString());
        if (j["done"].toString().isEmpty() || ! drum.existsAsFile()) return "The drum maker stopped without a result. Its notes are in " + job.folder.getFullPathName();
        r.drum = drum; r.note = j["note"].toString();
        return {};
    }

    void handleAsyncUpdate() override
    {
        std::vector<Result> done;
        { const juce::ScopedLock sl (lock); done.swap (results); }
        for (auto& r : done) if (onDone) onDone (r);
    }

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (DrumMaker)
};
} // namespace pt
