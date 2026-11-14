#pragma once

#include <JuceHeader.h>
#include <atomic>
#include <functional>
#include <optional>
#include "Pattern.h"
#include "Sampler.h"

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
    const pt::Pattern& pattern() const { return songData.current(); }

    void editCell (int row, int lane, const std::function<void (pt::Cell&)>& fn);
    void setRowsPerBeat (int rpb);
    void setBeatsPerBar (int bpb);
    void setPatternRows (int rows);

    bool loadLaneSample (int lane, const juce::File& file);   // false if it couldn't be read
    void useBuiltInSound (int lane, int sound);
    juce::String loadKitFolder (const juce::File& folder);   // returns a short report

    static juce::String laneParamId (int lane, const char* what) { return "lane" + juce::String (lane + 1) + "_" + what; }

    // Step view zoom: how many bars fit on screen. Saved with the project.
    int barsVisible = 4;

    // Shown by the editor.
    std::atomic<int>    playRow   { -1 };     // current row, -1 when stopped
    std::atomic<double> shownBpm  { 120.0 };  // host or own tempo
    std::atomic<juce::uint32> songVersion { 0 }; // bumps when the song/lanes change behind the editor's back

private:
    static juce::AudioProcessorValueTreeState::ParameterLayout createLayout();
    void makeDefaultSong();
    void setLaneSample (int lane, std::unique_ptr<pt::SampleData> s);
    std::unique_ptr<pt::SampleData> readSample (const juce::File& file);
    void scheduleTicks (double startBeat, double bpm, int numSamples, double sr);

    juce::SpinLock lock;   // guards songData and lane samples between editor and audio
    pt::Song songData;
    std::array<pt::Lane, pt::kMaxLanes> lanes;
    int numActiveLanes = pt::kDefaultLanes;
    pt::Sampler sampler;
    juce::AudioFormatManager formats;

    // Rows-per-beat changes are computed from the pattern as it was before the
    // first change, so going 4 -> 3 -> 4 gives back exactly what you had.
    std::optional<pt::Pattern> requantSource;

    // Transport
    double freeBeats = 0.0;
    double lastEndTick = -1.0e9;
    juce::int64 lastTick = std::numeric_limits<juce::int64>::min();

    static constexpr int kMaxTriggers = 1024;
    std::array<pt::Trigger, kMaxTriggers> triggers {};
    int numTriggers = 0;

    std::array<std::atomic<float>*, pt::kMaxLanes> pVol {}, pPan {}, pVel {};
    std::atomic<float>* pSync = nullptr;
    std::atomic<float>* pPlay = nullptr;
    std::atomic<float>* pBpm = nullptr;
    std::atomic<float>* pMaster = nullptr;

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (PIGTrackerAudioProcessor)
};
