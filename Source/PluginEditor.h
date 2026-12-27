#pragma once

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "StepView.h"
#include "TrackerView.h"
#include "PianoRollView.h"
#include "OrderList.h"
#include "DrumPanel.h"

// Left-hand strip for one lane: colour, sample name (click to load), volume, pan, velocity.
class LaneStrip : public juce::Component, public juce::FileDragAndDropTarget
{
public:
    LaneStrip (PIGTrackerAudioProcessor& p, int laneIndex);

    void paint (juce::Graphics&) override;
    void resized() override;
    void refresh();
    std::function<void (int)> onSelect;
    std::function<void (const juce::String&)> onMessage;
    void tick();      // shows how far this lane's drum is while one is being made
    void mouseDown (const juce::MouseEvent&) override { if (onSelect) onSelect (lane); }

    bool isInterestedInFileDrag (const juce::StringArray& files) override;
    void filesDropped (const juce::StringArray& files, int, int) override;

private:
    PIGTrackerAudioProcessor& proc;
    const int lane;
    juce::TextButton nameButton;
    juce::Slider vol, pan, vel;
    std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment> volA, panA, velA;
    std::unique_ptr<juce::FileChooser> chooser;
    bool dropHover = false;
    float making = -1;     // 0 - 1 while a drum is being made, else -1

    void showMenu();
    void load (const juce::File& f);
    void showTrackerSamples (const juce::File& f);   // a tracker file: which of its samples?
    void paintOverChildren (juce::Graphics&) override;
    void fileDragEnter (const juce::StringArray&, int, int) override { dropHover = true; repaint(); }
    void fileDragExit (const juce::StringArray&) override { dropHover = false; repaint(); }
};

class PIGTrackerAudioProcessorEditor : public juce::AudioProcessorEditor, private juce::Timer
{
public:
    explicit PIGTrackerAudioProcessorEditor (PIGTrackerAudioProcessor&);
    ~PIGTrackerAudioProcessorEditor() override;

    void paint (juce::Graphics&) override;
    void resized() override;
    bool keyPressed (const juce::KeyPress&) override;   // F5-F8 transport, from either view

private:
    PIGTrackerAudioProcessor& proc;
    juce::LookAndFeel_V4 lnf;
    bool playKeyHeld = false;          // the backslash key
    juce::uint32 playKeyAt = 0;

    juce::TextButton playButton { "Play" };
    juce::ToggleButton syncButton { "Sync to host" };
    juce::ToggleButton songModeButton { "Song mode" };
    juce::Slider bpmSlider;
    juce::Slider masterSlider;
    juce::TextButton outputsButton { "Outputs" };
    juce::Label bpmLabel, posLabel, statusLabel;
    // Attachments must be declared after the controls they attach to (destroyed first).
    std::unique_ptr<juce::AudioProcessorValueTreeState::ButtonAttachment> playA, syncA, songA;
    std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment> bpmA, masterA;

    juce::Slider rpbSlider, bpbSlider, lenSlider;
    juce::Label rpbLabel { {}, "Rows/beat" }, bpbLabel { {}, "Beats/bar" }, lenLabel { {}, "Length" };
    juce::TextButton prevPage { "<" }, nextPage { ">" };
    juce::Label pageLabel;
    juce::ToggleButton followButton { "Follow" };
    juce::ComboBox zoomBox;
    juce::TextButton kitButton { "Load kit folder..." };
    std::unique_ptr<juce::FileChooser> chooser;

    // Third row: patterns, views, tracker entry settings
    juce::Label patLabel { {}, "Pattern" }, octLabel { {}, "Octave" }, skipLabel { {}, "Skip" };
    juce::Slider patSlider, octSlider, skipSlider;
    juce::TextButton newPatButton { "New" }, clonePatButton { "Clone" };
    juce::TextButton undoButton { "Undo" }, redoButton { "Redo" };
    juce::TextButton stepTab { "Step" }, trackerTab { "Tracker" }, rollTab { "Piano roll" };
    juce::TextButton ordInsButton { "Ins" }, ordDelButton { "Del" }, ordMinusButton { "-" }, ordPlusButton { "+" };

    StepView stepView;
    TrackerView trackerView;
    PianoRollView rollView;
    OrderList orderList;
    juce::OwnedArray<LaneStrip> strips;
    DrumPanel drumPanel;
    juce::TextButton drumTab { "Drum knobs" };
    int trackerLane = 0, panelShown = 0;

    juce::uint32 seenVersion = 0;

    void timerCallback() override;
    void refreshPatternControls();
    void undoRedo (bool redo);
    void updatePageLabel();
    void setViewMode (int mode);
    void openRoll (int row, int lane);   // the piano roll at this place
    void refreshEntrySettings();
    void selectLane (int lane);
    void showOutputs();                  // which lane goes to which output
    void fitPanel (int heightBefore);
    int panelHeight() const { return proc.panelOpen ? drumPanel.wantedHeight() : 0; }

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (PIGTrackerAudioProcessorEditor)
};
