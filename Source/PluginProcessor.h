#pragma once

#include <JuceHeader.h>
#include <atomic>
#include <functional>
#include <optional>
#include "Pattern.h"
#include "History.h"
#include "Sampler.h"
#include "DrumKnobs.h"
#include "DrumMaker.h"

class PIGTrackerAudioProcessor : public juce::AudioProcessor
{
public:
    PIGTrackerAudioProcessor();
    ~PIGTrackerAudioProcessor() override = default;

    void prepareToPlay (double sampleRate, int samplesPerBlock) override;
    void releaseResources() override {}
    bool isBusesLayoutSupported (const BusesLayout& layouts) const override;
    void processBlock (juce::AudioBuffer<float>&, juce::MidiBuffer&) override;

    juce::AudioProcessorEditor* createEditor() override;
    bool hasEditor() const override { return true; }

    const juce::String getName() const override { return JucePlugin_Name; }
    bool acceptsMidi() const override  { return true; }
    bool producesMidi() const override { return true; }   // reserved for Phase 3 MIDI out
    bool isMidiEffect() const override { return false; }
    double getTailLengthSeconds() const override { return 0.0; }

    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram (int) override {}
    const juce::String getProgramName (int) override { return {}; }
    void changeProgramName (int, const juce::String&) override {}

    void getStateInformation (juce::MemoryBlock& destData) override;
    void setStateInformation (const void* data, int sizeInBytes) override;

    //==========================================================================
    // Used by the editor (message thread only).
    juce::AudioProcessorValueTreeState params;

    int numLanes() const { return numActiveLanes; }
    const pt::Lane& lane (int i) const { return lanes[(size_t) i]; }
    const pt::Song& song() const { return songData; }

    // The pattern being edited (both views show it).
    int editPatternIndex() const { return editPattern; }
    const pt::Pattern& pattern() const { return songData.patterns[(size_t) editPattern]; }
    void setEditPattern (int index);
    int  newPattern();     // empty pattern with the same shape as the current one; returns its index
    int  clonePattern();   // copy of the current pattern; returns its index

    // Order list
    void setOrderPattern (int orderIndex, int patternIndex);
    void insertOrder (int orderIndex);   // inserts a copy of that entry before it
    void deleteOrder (int orderIndex);

    void editCell (int row, int lane, const std::function<void (pt::Cell&)>& fn);
    // Any other change to the edit pattern, as one step to undo. fn gets a copy, which then takes the pattern's place.
    void changePattern (const std::function<void (pt::Pattern&)>& fn);

    // Undo and redo: notes, pattern length and grid, new patterns, the order list. Not the knobs, those belong to the host.
    // Everything between beginGesture and endGesture (one drag of the mouse) is one step.
    bool undo();
    bool redo();
    bool canUndo() const { return history.canUndo(); }
    bool canRedo() const { return history.canRedo(); }
    void beginGesture() { history.beginGesture(); }
    void endGesture()   { history.endGesture(); }

    void insertRow (int row, int lane);
    void deleteRow (int row, int lane);
    void setRowsPerBeat (int rpb);
    void setBeatsPerBar (int bpb);
    void setPatternRows (int rows);

    void previewNote (int lane, int note, int vol);   // audition a note typed in the tracker

    // Transport keys (IT's F5-F8). A plugin can't move the host's playhead, so
    // these switch to our own clock (Sync off) at the host's current tempo.
    void playSongFromTop();
    void resumePlayback();            // on from the row where it last stopped
    void forgetPosition() { resumeBeat = 0.0; }
    int  resumeRow() const;           // that row, in its own pattern
    void playPatternFrom (int row);   // loops the edit pattern from this row
    void playFromRow (int row);       // song mode: from this row of the edit pattern's place in the order list
    void stopPlayback();

    bool loadLaneSample (int lane, const juce::File& file);   // false if it couldn't be read
    // Tracker files (.it): the samples in one, and loading one of them. It plays at the speed the song plays it at most.
    struct TrackerSample { int number = 0; juce::String name; double rate = 0, seconds = 0; int hits = 0; juce::String problem; };
    static std::vector<TrackerSample> trackerSamples (const juce::File& file, juce::String& error);
    bool loadLaneTrackerSample (int lane, const juce::File& file, int number);
    void useBuiltInSound (int lane, int sound);
    juce::String loadKitFolder (const juce::File& folder);   // returns a short report

    // Drums made by the engine (.blastdrum)
    bool loadLaneDrum (int lane, const juce::File& file);         // false if it isn't one; sets the lane's knobs to the drum's own settings
    bool stepLaneDrum (int lane, int direction);                  // the next or previous drum in its folder
    juce::String moveLaneDrum (int lane, const juce::File& folder);   // puts the drum's file into another folder; what went wrong, or nothing
    juce::File laneDrumFile (int lane) const;                     // where it is now, or no file
    bool saveLaneDrum (int lane, const juce::File& file);         // the drum with the knobs as they are now
    void resetLaneDrum (int lane);                                // knobs back to where the drum starts
    // Each lane plays through Main (0) or one of the extra outputs (1 - kLaneOutputs), so it can have its own track in the DAW.
    void setLaneOutput (int lane, int output);
    void separateOutputs (bool separate);                         // every lane on its own output, or all on Main
    bool hasLaneOutputs() const { return getBusCount (false) > 1; }   // not in the standalone app
    bool outputReady (int output) const { const auto* b = getBus (false, output); return b != nullptr && b->isEnabled(); }

    void hitLane (int lane, int vol);                             // play it once
    void compareLane (int lane, bool playSample);                 // the lane's sample instead of its drum, or back

    // A drum made from the lane's sample, in the background. When it's ready the lane plays it.
    juce::String makeLaneDrum (int lane, int kind, int strength, int softStrength = 20); // returns what went wrong, or nothing
    // A soft hit of what is on the lane, for the maker. It isn't played, isn't saved with the project, and goes when the lane gets another sample.
    bool setSoftSample (int lane, const juce::File& file, int number = 0);
    void clearSoftSample (int lane);
    const pt::SampleData* softSample (int lane) const { return softSamples[(size_t) lane].get(); }
    int likelySoftStrength (int lane, int strength) const;        // from how much quieter it is
    void cancelLaneDrum (int lane) { maker.cancel (lane); }
    pt::DrumMaker::State makerState (int lane) const { return maker.state (lane); }
    std::function<void (const juce::String&)> onMakerMessage;     // the editor sets this while it's open
    static juce::String knobParamId (int lane, int knob) { return "lane" + juce::String (lane + 1) + "_x_" + pt::knobs::all()[(size_t) knob].id; }

    static juce::String laneParamId (int lane, const char* what) { return "lane" + juce::String (lane + 1) + "_" + what; }

    // Editor settings saved with the project.
    int barsVisible = 4;   // step view zoom
    int viewMode = 0;      // 0 = step view, 1 = tracker view, 2 = piano roll
    int octave = 5;        // tracker note entry octave (5: Z = C-5 = the sample's own pitch)
    int editStep = 1;      // rows the tracker cursor moves after entering something
    int selectedLane = 0;  // the lane the drum panel shows
    bool panelOpen = true, panelMore = false;
    bool rollPitch = false; // piano roll: false = one row per lane, true = a keyboard for the selected lane
    bool rollSnap = true;   // piano roll: notes snap to the grid
    int rollBars = 2;       // piano roll: bars across the window
    int trackerColumns = 3; // channel separation in the tracker: 0 none, 1 dividers, 2 stripes, 3 both

    // Shown by the editor.
    std::atomic<int>    playRow     { -1 };    // current row, -1 when stopped
    std::atomic<double> playTime    { -1.0 };  // the same as an exact place in rows, -1 when stopped
    std::atomic<int>    playOrder   { -1 };    // current order-list entry (song mode), else -1
    std::atomic<int>    playPattern { -1 };    // pattern playing now, -1 when stopped
    std::atomic<double> shownBpm    { 120.0 }; // host or own tempo
    std::atomic<juce::uint32> songVersion { 0 }; // bumps when the song/lanes change behind the editor's back

private:
    static juce::AudioProcessorValueTreeState::ParameterLayout createLayout();
    static BusesProperties outputBuses();
    void makeDefaultSong();
    void showSong (pt::Song&& s, int pattern);   // after undo and redo
    void setLaneSample (int lane, std::unique_ptr<pt::SampleData> s);
    std::unique_ptr<pt::SampleData> readSample (const juce::File& file);
    static std::unique_ptr<pt::SampleData> readTrackerSample (const juce::File& file, int number);

    struct Segment { const pt::Pattern* pattern; int patternIndex; int orderIndex; double start, end; };
    bool locate (double beat, bool songMode, Segment& seg) const;
    void scheduleNotes (double startBeat, double bpm, int numSamples, double sr, bool songMode);
    void addTrigger (int offset, int lane, const pt::TickEvent& ev, uint64_t place);
    void setLaneDrum (int lane, std::unique_ptr<pt::DrumData> d, bool useItsSettings);
    void playTrigger (const pt::Trigger& t);

    juce::SpinLock lock;   // guards songData, editPattern and lane samples between editor and audio
    pt::Song songData;
    int editPattern = 0;
    pt::History history;   // message thread only
    std::array<pt::Lane, pt::kMaxLanes> lanes;
    int numActiveLanes = pt::kDefaultLanes;
    pt::Sampler sampler;
    pt::drum::Player drums;
    uint64_t handHits = 0;   // hits that aren't in the song (typed, or played while stopped) just count up
    juce::AudioFormatManager formats;
    pt::DrumMaker maker;
    std::array<std::unique_ptr<pt::SampleData>, pt::kMaxLanes> softSamples;
    void drumMade (const pt::DrumMaker::Result& r);

    // Rows-per-beat changes are computed from the pattern as it was before the
    // first change, so going 4 -> 3 -> 4 gives back exactly what you had.
    std::optional<pt::Pattern> requantSource;

    // Transport
    double freeBeats = 0.0;
    std::atomic<double> resumeBeat { 0.0 };          // where free playback is, and after a stop where it was
    double resumePoint (int& row) const;
    std::atomic<double> pendingStartBeat { -1.0 };   // set by the transport keys
    void startFreeAt (double beat, bool songMode);
    double lastEndBeat = -1.0e9;
    double lastWindowEnd = -1.0e9;   // everything before this beat has been played

    static constexpr int kMaxTriggers = 1024;
    std::array<pt::Trigger, kMaxTriggers> triggers {};
    int numTriggers = 0;

    struct Preview { int lane, note, vol; };
    std::array<Preview, 16> previews {};
    int numPreviews = 0;   // guarded by lock

    std::array<std::atomic<float>*, pt::kMaxLanes> pVol {}, pPan {}, pVel {};
    std::array<std::array<std::atomic<float>*, pt::knobs::Count>, pt::kMaxLanes> pKnob {};
    std::atomic<float>* pSync = nullptr;
    std::atomic<float>* pPlay = nullptr;
    std::atomic<float>* pBpm = nullptr;
    std::atomic<float>* pMaster = nullptr;
    std::atomic<float>* pSongMode = nullptr;

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (PIGTrackerAudioProcessor)
};
