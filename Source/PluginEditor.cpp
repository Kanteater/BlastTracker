#include "PluginEditor.h"
#include "BuiltInKit.h"
#include "Colours.h"

namespace C = pt::colours;

namespace
{
    constexpr int kStripW = 270;
    constexpr int kTopH   = 112;
    constexpr int kOrderW = 104;

    juce::File defaultSampleFolder()
    {
        auto f = juce::File::getSpecialLocation (juce::File::userMusicDirectory).getChildFile ("Instrument Samples");
        return f.isDirectory() ? f : juce::File::getSpecialLocation (juce::File::userMusicDirectory);
    }

    void setupKnob (juce::Slider& s, const juce::String& tip)
    {
        s.setSliderStyle (juce::Slider::RotaryHorizontalVerticalDrag);
        s.setTextBoxStyle (juce::Slider::NoTextBox, false, 0, 0);
        s.setTooltip (tip);
        s.setPopupDisplayEnabled (true, true, nullptr);
    }

    juce::String outputName (int output) { return output == 0 ? juce::String ("Main") : "Out " + juce::String (output); }

    // Main and the extra outputs as menu items, numbered from firstId
    juce::PopupMenu outputMenu (PIGTrackerAudioProcessor& p, int lane, int firstId)
    {
        juce::PopupMenu m;
        for (int o = 0; o <= pt::kLaneOutputs; ++o)
        {
            if (o == 1) m.addSeparator();
            m.addItem (firstId + o, outputName (o), o == 0 || p.outputReady (o), p.lane (lane).output == o);
        }
        return m;
    }

    void setupIncDec (juce::Slider& s, double lo, double hi)
    {
        s.setSliderStyle (juce::Slider::IncDecButtons);
        s.setTextBoxStyle (juce::Slider::TextBoxLeft, false, 40, 22);
        s.setRange (lo, hi, 1.0);
        s.setIncDecButtonsMode (juce::Slider::incDecButtonsDraggable_Vertical);
    }
}

//==============================================================================
LaneStrip::LaneStrip (PIGTrackerAudioProcessor& p, int laneIndex) : proc (p), lane (laneIndex)
{
    addAndMakeVisible (nameButton);
    nameButton.setTooltip ("Click to load a drum or a sample, or drop a file here. Tracker files (.it) work too");
    nameButton.onClick = [this] { showMenu(); };

    setupKnob (vol, "Volume");
    setupKnob (pan, "Pan");
    setupKnob (vel, "Velocity sensitivity for MIDI input (0 = always full)");
    for (auto* s : { &vol, &pan, &vel }) addAndMakeVisible (*s);

    using A = juce::AudioProcessorValueTreeState::SliderAttachment;
    volA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "vol"), vol);
    panA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "pan"), pan);
    velA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "vel"), vel);
    vol.setDoubleClickReturnValue (true, 0.0);
    pan.setDoubleClickReturnValue (true, 0.0);
    vel.setDoubleClickReturnValue (true, 0.7);
    addMouseListener (this, true);          // a click anywhere on the strip picks the lane
    refresh();
}

void LaneStrip::refresh()
{
    const auto& ln = proc.lane (lane);
    nameButton.setButtonText (ln.name);
    nameButton.setColour (juce::TextButton::buttonColourId, C::panel);
    nameButton.setColour (juce::TextButton::textColourOffId, ln.name.startsWith ("missing") ? juce::Colours::orangered : C::text);
    for (auto* s : { &vol, &pan, &vel })
        s->setColour (juce::Slider::rotarySliderFillColourId, ln.colour);
    repaint();
}

void LaneStrip::paint (juce::Graphics& g)
{
    const auto& ln = proc.lane (lane);
    const bool picked = proc.panelOpen && proc.selectedLane == lane;
    g.setColour (picked ? C::barRow.darker (0.2f) : lane % 2 == 0 ? C::background : C::background.brighter (0.04f));
    g.fillRect (getLocalBounds());
    g.setColour (ln.colour);
    g.fillRect (getLocalBounds().removeFromLeft (picked ? 9 : 6).reduced (0, 2));
    if (dropHover) { g.setColour (C::accent); g.drawRect (getLocalBounds(), 2); }
}

void LaneStrip::resized()
{
    auto r = getLocalBounds().reduced (2);
    r.removeFromLeft (8);
    const int k = juce::jmin (38, r.getHeight() + 6);
    vel.setBounds (r.removeFromRight (k));
    pan.setBounds (r.removeFromRight (k));
    vol.setBounds (r.removeFromRight (k));
    nameButton.setBounds (r.reduced (2, juce::jmax (2, (r.getHeight() - 26) / 2)));
}

bool LaneStrip::isInterestedInFileDrag (const juce::StringArray& files)
{
    return files.size() == 1 && juce::File (files[0]).hasFileExtension ("wav;aif;aiff;flac;blastdrum;it");
}

void LaneStrip::filesDropped (const juce::StringArray& files, int, int)
{
    dropHover = false;
    load (juce::File (files[0]));
}

void LaneStrip::load (const juce::File& f)
{
    if (f.hasFileExtension ("it")) { showTrackerSamples (f); return; }
    const bool ok = pt::drumfile::isDrum (f) ? proc.loadLaneDrum (lane, f) : proc.loadLaneSample (lane, f);
    if (onMessage) onMessage (ok ? juce::String() : "Couldn't read " + f.getFileName());
    refresh();
    if (onSelect) onSelect (lane);
}

void LaneStrip::showTrackerSamples (const juce::File& f)
{
    if (onSelect) onSelect (lane);
    juce::Component::SafePointer<LaneStrip> safe (this);
    const auto error = DrumPanel::askForTrackerSample (proc, f, "which sample?", nameButton, [safe, f] (int id)
    {
        if (safe == nullptr) return;
        const bool ok = safe->proc.loadLaneTrackerSample (safe->lane, f, id);
        if (safe->onMessage) safe->onMessage (ok ? juce::String() : "Couldn't read that sample");
        safe->refresh();
        if (safe->onSelect) safe->onSelect (safe->lane);
    });
    if (onMessage) onMessage (error);
}

void LaneStrip::tick()
{
    const auto s = proc.makerState (lane);
    const float now = s.what == pt::DrumMaker::State::Working ? s.progress : s.what == pt::DrumMaker::State::Waiting ? 0.0f : -1.0f;
    if (now != making) { making = now; repaint(); }
}

void LaneStrip::paintOverChildren (juce::Graphics& g)
{
    if (const int out = proc.lane (lane).output; out > 0 && proc.hasLaneOutputs())          // not on Main: a small number on the name
    {
        const auto r = nameButton.getBounds().reduced (4).removeFromRight (16).withSizeKeepingCentre (16, 14).toFloat();
        g.setColour (C::outside); g.fillRoundedRectangle (r, 3.0f);
        g.setColour (C::accent);
        g.setFont (juce::FontOptions (11.0f));
        g.drawText (juce::String (out), r, juce::Justification::centred);
    }
    if (making < 0) return;
    const auto r = nameButton.getBounds().reduced (4, 0).removeFromBottom (4).toFloat();
    g.setColour (C::outside); g.fillRect (r);
    g.setColour (C::accent);  g.fillRect (r.withWidth (r.getWidth() * making));
}

void LaneStrip::showMenu()
{
    juce::PopupMenu builtIns, drums, m;
    const auto drumList = DrumPanel::addDrums (drums, proc, lane, 1000);
    const bool hasDrum = proc.lane (lane).drum != nullptr;
    for (int i = 0; i < pt::kit::kNumBuiltIns; ++i)
    {
        if (i == pt::kit::kNumSounds) builtIns.addSeparator();
        const auto& cur = proc.lane (lane);
        builtIns.addItem (100 + i, pt::kit::soundName (i), true, ! hasDrum && cur.sample && cur.sample->builtIn == i);
    }

    const auto& ln = proc.lane (lane);
    m.addSectionHeader ("Lane " + juce::String (lane + 1) + "  (MIDI note " + juce::String (ln.midiNote) + " "
                        + juce::MidiMessage::getMidiNoteName (ln.midiNote, true, true, 3) + ")");
    m.addSubMenu ("Drum (with knobs)", drums, true, nullptr, hasDrum);
    m.addItem (1, "Load sample...");
    m.addSubMenu ("Built-in sound", builtIns);
    if (proc.hasLaneOutputs()) m.addSubMenu ("Output: " + outputName (ln.output), outputMenu (proc, lane, 50));

    juce::Component::SafePointer<LaneStrip> safe (this);
    m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&nameButton), [safe, drumList] (int id)
    {
        if (safe == nullptr || id == 0) return;
        if (id >= 1000) { safe->proc.loadLaneDrum (safe->lane, drumList[id - 1000]); safe->refresh(); return; }
        if (id >= 100) { safe->proc.useBuiltInSound (safe->lane, id - 100); safe->refresh(); return; }
        if (id >= 50)  { safe->proc.setLaneOutput (safe->lane, id - 50); safe->repaint(); return; }

        const auto& cur = safe->proc.lane (safe->lane);
        const auto start = (cur.sample && cur.sample->file.existsAsFile()) ? cur.sample->file.getParentDirectory()
                                                                          : defaultSampleFolder();
        safe->chooser = std::make_unique<juce::FileChooser> ("Load a sample for lane " + juce::String (safe->lane + 1),
                                                             start, "*.wav;*.aif;*.aiff;*.flac;*.it");
        safe->chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles,
                                    [safe] (const juce::FileChooser& fc)
        {
            if (safe == nullptr || fc.getResult() == juce::File()) return;
            safe->load (fc.getResult());
            safe->refresh();
        });
    });
}

//==============================================================================
PIGTrackerAudioProcessorEditor::PIGTrackerAudioProcessorEditor (PIGTrackerAudioProcessor& p)
    : AudioProcessorEditor (&p), proc (p), stepView (p), trackerView (p), rollView (p), orderList (p), drumPanel (p)
{
    lnf.setColourScheme ({ 0xff24201d, 0xff181614, 0xff24201d, 0xff5a3f36, 0xffd8d0c4, 0xffd8a04a,
                           0xffffffff, 0xff34302c, 0xffd8d0c4 });
    setLookAndFeel (&lnf);

    using BA = juce::AudioProcessorValueTreeState::ButtonAttachment;
    using SA = juce::AudioProcessorValueTreeState::SliderAttachment;

    playButton.setClickingTogglesState (true);
    playButton.setColour (juce::TextButton::buttonOnColourId, C::barRow.brighter (0.3f));
    playButton.setTooltip ("Play from the top, or stop, when Sync is off. Keys: \\ goes on from where it stopped, Shift+\\ starts from the top");
    playA = std::make_unique<BA> (proc.params, "play", playButton);
    syncA = std::make_unique<BA> (proc.params, "sync", syncButton);
    syncButton.setTooltip ("On: follow the host's tempo, play/stop and position. Off: use our own BPM and Play.");
    songA = std::make_unique<BA> (proc.params, "songMode", songModeButton);
    songModeButton.setTooltip ("On: play the order list. Off: loop the pattern you're editing.");

    bpmSlider.setSliderStyle (juce::Slider::LinearBar);
    bpmSlider.setTextValueSuffix (" BPM");
    bpmA = std::make_unique<SA> (proc.params, "bpm", bpmSlider);
    bpmSlider.setNumDecimalPlacesToDisplay (1);

    masterSlider.setSliderStyle (juce::Slider::LinearBar);
    masterSlider.setTextValueSuffix (" dB");
    masterA = std::make_unique<SA> (proc.params, "master", masterSlider);
    masterSlider.setTooltip ("Master volume, for all outputs");
    outputsButton.setTooltip ("Send lanes to their own outputs, so each can have its own track and effects in your DAW");
    outputsButton.onClick = [this] { showOutputs(); };
    masterSlider.setDoubleClickReturnValue (true, 0.0);

    for (auto* l : { &bpmLabel, &posLabel, &statusLabel, &pageLabel })
    {
        l->setColour (juce::Label::textColourId, C::text);
        l->setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 13.0f, juce::Font::plain));
    }
    statusLabel.setColour (juce::Label::textColourId, C::dimText);
    pageLabel.setJustificationType (juce::Justification::centred);

    setupIncDec (rpbSlider, 1, 32);
    setupIncDec (bpbSlider, 1, 32);
    setupIncDec (lenSlider, 1, pt::kMaxRows);
    rpbSlider.setTooltip ("Rows per beat = grid density (4 = 16ths, 8 = 32nds, 3 or 6 = triplets). Hits keep their timing.");
    bpbSlider.setTooltip ("Beats per bar. One page = one bar.");
    lenSlider.setTooltip ("Pattern length in rows (1-200)");
    rpbSlider.onValueChange = [this] { proc.setRowsPerBeat ((int) rpbSlider.getValue()); refreshPatternControls(); };
    bpbSlider.onValueChange = [this] { proc.setBeatsPerBar ((int) bpbSlider.getValue()); refreshPatternControls(); };
    lenSlider.onValueChange = [this] { proc.setPatternRows ((int) lenSlider.getValue()); refreshPatternControls(); };
    for (auto* l : { &rpbLabel, &bpbLabel, &lenLabel })
    {
        l->setColour (juce::Label::textColourId, C::dimText);
        l->setJustificationType (juce::Justification::centredRight);
    }

    // Patterns
    setupIncDec (patSlider, 0, pt::kMaxPatterns - 1);
    patSlider.setTooltip ("Pattern being edited");
    patSlider.onValueChange = [this] { proc.setEditPattern ((int) patSlider.getValue()); refreshPatternControls(); };
    newPatButton.setTooltip ("Make a new empty pattern (same length and grid)");
    clonePatButton.setTooltip ("Copy this pattern into a new one");
    newPatButton.onClick   = [this] { proc.newPattern(); refreshPatternControls(); };
    clonePatButton.onClick = [this] { proc.clonePattern(); refreshPatternControls(); };

    undoButton.setTooltip ("Undo the last change to the notes, the grid or the order list (Cmd+Z)");
    redoButton.setTooltip ("Do it again (Cmd+Shift+Z)");
    undoButton.onClick = [this] { undoRedo (false); };
    redoButton.onClick = [this] { undoRedo (true); };

    // Views
    for (auto* b : { &stepTab, &trackerTab, &rollTab })
    {
        b->setClickingTogglesState (true);
        b->setRadioGroupId (1);
        b->setColour (juce::TextButton::buttonOnColourId, C::barRow.brighter (0.3f));
    }
    stepTab.onClick    = [this] { if (stepTab.getToggleState())    setViewMode (0); };
    trackerTab.onClick = [this] { if (trackerTab.getToggleState()) setViewMode (1); };
    rollTab.onClick    = [this] { if (rollTab.getToggleState())    setViewMode (2); };
    stepView.onManyNotes = trackerView.onManyNotes = [this] (int row, int lane) { openRoll (row, lane); };

    // Tracker note entry
    setupIncDec (octSlider, 0, 9);
    setupIncDec (skipSlider, 0, 16);
    octSlider.setTooltip ("Octave for note entry (also / and * keys). 5 = C-5 = the sample's own pitch");
    skipSlider.setTooltip ("Rows the cursor moves down after you enter something");
    octSlider.onValueChange  = [this] { proc.octave = (int) octSlider.getValue(); };
    skipSlider.onValueChange = [this] { proc.editStep = (int) skipSlider.getValue(); };
    trackerView.onSettingsChanged = [this] { refreshEntrySettings(); };

    // Order list
    orderList.onEdited = [this] { refreshPatternControls(); };
    ordInsButton.setTooltip ("Insert an order entry (copy of the selected one)");
    ordDelButton.setTooltip ("Delete the selected order entry");
    ordMinusButton.setTooltip ("Previous pattern number for this entry");
    ordPlusButton.setTooltip ("Next pattern number for this entry");
    ordInsButton.onClick   = [this] { orderList.insertEntry(); };
    ordDelButton.onClick   = [this] { orderList.deleteEntry(); };
    ordMinusButton.onClick = [this] { orderList.changeSelected (-1); };
    ordPlusButton.onClick  = [this] { orderList.changeSelected (1); };

    for (auto* l : { &patLabel, &octLabel, &skipLabel })
    {
        l->setColour (juce::Label::textColourId, C::dimText);
        l->setJustificationType (juce::Justification::centredRight);
    }

    prevPage.onClick = [this] { stepView.follow = false; followButton.setToggleState (false, juce::dontSendNotification); stepView.setPage (stepView.getPage() - 1); };
    nextPage.onClick = [this] { stepView.follow = false; followButton.setToggleState (false, juce::dontSendNotification); stepView.setPage (stepView.getPage() + 1); };
    followButton.setToggleState (true, juce::dontSendNotification);
    followButton.setTooltip ("Turn the page with the playhead");
    followButton.onClick = [this] { stepView.follow = trackerView.follow = rollView.follow = followButton.getToggleState(); };
    stepView.onPageChanged = [this] { updatePageLabel(); };

    for (int b : { 1, 2, 4, 8, 16 }) zoomBox.addItem ("Show " + juce::String (b) + (b == 1 ? " bar" : " bars"), b);
    zoomBox.setSelectedId (proc.barsVisible, juce::dontSendNotification);
    zoomBox.setTooltip ("How many bars fit on screen");
    zoomBox.onChange = [this]
    {
        // keep the bar that's currently first on screen in view
        const int firstBar = stepView.getPage() * proc.barsVisible;
        proc.barsVisible = juce::jmax (1, zoomBox.getSelectedId());
        stepView.setPage (firstBar / proc.barsVisible);
        refreshPatternControls();
    };

    kitButton.setTooltip ("Pick a folder of drum samples; files are matched to lanes by name (kick, snare, hat...)");
    kitButton.onClick = [this]
    {
        chooser = std::make_unique<juce::FileChooser> ("Choose a folder of drum samples", defaultSampleFolder());
        juce::Component::SafePointer<PIGTrackerAudioProcessorEditor> safe (this);
        chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectDirectories,
                              [safe] (const juce::FileChooser& fc)
        {
            if (safe == nullptr || fc.getResult() == juce::File()) return;
            safe->statusLabel.setText (safe->proc.loadKitFolder (fc.getResult()), juce::dontSendNotification);
            for (auto* s : safe->strips) s->refresh();
        });
    };

    for (auto* c : std::initializer_list<juce::Component*> { &playButton, &syncButton, &bpmSlider, &bpmLabel, &posLabel,
                                                             &masterSlider, &rpbSlider, &bpbSlider, &lenSlider, &rpbLabel,
                                                             &bpbLabel, &lenLabel, &prevPage, &nextPage, &pageLabel,
                                                             &followButton, &zoomBox, &kitButton, &statusLabel, &stepView,
                                                             &songModeButton, &outputsButton, &patLabel, &patSlider, &newPatButton, &clonePatButton, &undoButton, &redoButton,
                                                             &stepTab, &trackerTab, &rollTab, &octLabel, &octSlider, &skipLabel, &skipSlider, &drumTab })
        addAndMakeVisible (c);
    outputsButton.setVisible (proc.hasLaneOutputs());
    addChildComponent (drumPanel);
    for (auto* c : std::initializer_list<juce::Component*> { &trackerView, &rollView, &orderList, &ordInsButton, &ordDelButton,
                                                             &ordMinusButton, &ordPlusButton })
        addChildComponent (c);

    for (int l = 0; l < proc.numLanes(); ++l)
    {
        auto* strip = strips.add (new LaneStrip (proc, l));
        strip->onSelect = [this] (int lane) { selectLane (lane); };
        strip->onMessage = [this] (const juce::String& t) { statusLabel.setText (t, juce::dontSendNotification); };
        addAndMakeVisible (strip);
    }
    stepView.onLaneClicked = [this] (int lane) { selectLane (lane); };
    rollView.onLaneClicked = [this] (int lane) { selectLane (lane); };

    // The drum knobs along the bottom
    drumTab.setClickingTogglesState (true);
    drumTab.setToggleState (proc.panelOpen, juce::dontSendNotification);
    drumTab.setColour (juce::TextButton::buttonOnColourId, C::barRow.brighter (0.3f));
    drumTab.setTooltip ("Show or hide the knobs of the selected lane");
    drumTab.onClick = [this] { const int before = panelHeight(); proc.panelOpen = drumTab.getToggleState(); fitPanel (before); };
    drumPanel.onResize = [this] { fitPanel (panelShown); };
    drumPanel.onMessage = [this] (const juce::String& t) { statusLabel.setText (t, juce::dontSendNotification); };
    proc.onMakerMessage = drumPanel.onMessage;

    refreshPatternControls();
    refreshEntrySettings();
    seenVersion = proc.songVersion.load();

    setWantsKeyboardFocus (true);   // so F5-F8 work in the step view too
    setResizable (true, true);
    panelShown = panelHeight();
    drumPanel.setVisible (proc.panelOpen);
    setResizeLimits (1040, 420 + panelShown, 2600, 1600);
    setSize (1180, 540 + panelShown);
    setViewMode (proc.viewMode);
    startTimerHz (15);
}

PIGTrackerAudioProcessorEditor::~PIGTrackerAudioProcessorEditor()
{
    proc.onMakerMessage = nullptr;
    setLookAndFeel (nullptr);
}

// IT transport keys. Unhandled keys from the tracker view and order list end up here too.
bool PIGTrackerAudioProcessorEditor::keyPressed (const juce::KeyPress& key)
{
    const int code = key.getKeyCode();
    const bool tracker = proc.viewMode == 1;
    const int here = tracker ? trackerView.getCursorRow()
                   : proc.viewMode == 2 ? (int) rollView.firstRowShown()
                             : stepView.getPage() * stepView.rowsPerPage();   // first row on screen

    if (key.getModifiers().isCommandDown() && (code == 'Z' || code == 'z'))
    {
        undoRedo (key.getModifiers().isShiftDown());
        return true;
    }
    // Start and stop on one key. It goes on from where it stopped; with Shift from the top, like the Play button. No view uses it, Return would also press whatever
    // button was clicked last, and the space bar is the DAW's. With Sync on the DAW does the playing.
    if ((key.getTextCharacter() == '\\' || key.getTextCharacter() == '|') && ! key.getModifiers().isCommandDown() && ! key.getModifiers().isCtrlDown() && ! key.getModifiers().isAltDown())
    {
        if (proc.params.getRawParameterValue ("sync")->load() > 0.5f) return false;
        const auto now = juce::Time::getMillisecondCounter();
        const bool repeating = playKeyHeld && now - playKeyAt < 1000 && juce::KeyPress::isKeyCurrentlyDown (code);          // held down
        playKeyHeld = true; playKeyAt = now;
        if (repeating) return true;
        auto* prm = proc.params.getParameter ("play");
        if (prm->getValue() > 0.5f)                proc.stopPlayback();
        else if (key.getModifiers().isShiftDown()) prm->setValueNotifyingHost (1.0f);
        else                                       proc.resumePlayback();
        return true;
    }
    if (code == juce::KeyPress::F5Key) { proc.playSongFromTop(); return true; }
    if (code == juce::KeyPress::F6Key) { proc.playPatternFrom (0); return true; }
    if (code == juce::KeyPress::F7Key) { proc.playFromRow (here); return true; }
    if (code == juce::KeyPress::F8Key)
    {
        // Like IT: first press stops where you are (the cursor stays on the last
        // row played, so F7 carries on from there); pressing it again goes to the top.
        const bool playing = proc.params.getRawParameterValue ("play")->load() > 0.5f
                          && proc.params.getRawParameterValue ("sync")->load() < 0.5f;
        if (playing)
            proc.stopPlayback();
        else
        {
            proc.forgetPosition();
            trackerView.cursorToTop();
            stepView.setPage (0);
            rollView.showAt (0, proc.selectedLane);
        }
        return true;
    }
    return false;
}

void PIGTrackerAudioProcessorEditor::undoRedo (bool redo)
{
    if (redo ? proc.redo() : proc.undo()) refreshPatternControls();
}

void PIGTrackerAudioProcessorEditor::setViewMode (int mode)
{
    proc.viewMode = mode;
    const bool tracker = mode == 1, step = mode == 0;
    (step ? stepTab : tracker ? trackerTab : rollTab).setToggleState (true, juce::dontSendNotification);

    stepView.setVisible (step);
    rollView.setVisible (mode == 2);
    for (auto* s : strips) s->setVisible (step);
    for (auto* c : std::initializer_list<juce::Component*> { &prevPage, &nextPage, &pageLabel, &zoomBox })
        c->setVisible (step);

    for (auto* c : std::initializer_list<juce::Component*> { &trackerView, &orderList, &ordInsButton, &ordDelButton,
                                                             &ordMinusButton, &ordPlusButton, &octLabel, &octSlider,
                                                             &skipLabel, &skipSlider })
        c->setVisible (tracker);

    resized();
    repaint();
    if (tracker && isShowing()) trackerView.grabKeyboardFocus();
    if (mode == 2 && isShowing()) rollView.grabKeyboardFocus();
}

void PIGTrackerAudioProcessorEditor::openRoll (int row, int lane)
{
    selectLane (lane);
    setViewMode (2);
    rollView.showAt (row, lane);
}

// The window grows and shrinks with the panel, so the grid keeps its size.
void PIGTrackerAudioProcessorEditor::fitPanel (int heightBefore)
{
    const int grid = getHeight() - heightBefore;
    panelShown = panelHeight();
    drumPanel.setVisible (proc.panelOpen);
    drumPanel.refresh();
    setResizeLimits (1040, 420 + panelShown, 2600, 1600);
    setSize (getWidth(), juce::jmax (420, grid) + panelShown);
    resized();
    repaint();
}

void PIGTrackerAudioProcessorEditor::selectLane (int lane)
{
    lane = juce::jlimit (0, proc.numLanes() - 1, lane);
    if (lane == proc.selectedLane) return;
    proc.selectedLane = lane;
    drumPanel.refresh();
    for (auto* s : strips) s->repaint();
    rollView.repaint();
}

void PIGTrackerAudioProcessorEditor::showOutputs()
{
    juce::PopupMenu m;
    int apart = 0;
    for (int l = 0; l < proc.numLanes(); ++l) apart += proc.lane (l).output == l % pt::kLaneOutputs + 1;
    int onMain = 0;
    for (int l = 0; l < proc.numLanes(); ++l) onMain += proc.lane (l).output == 0;
    m.addItem (1, "Every lane on its own output", true, apart == proc.numLanes());
    m.addItem (2, "Everything on Main", true, onMain == proc.numLanes());
    m.addSeparator();
    for (int l = 0; l < proc.numLanes(); ++l)
        m.addSubMenu (juce::String (l + 1) + "  " + proc.lane (l).name + ":  " + outputName (proc.lane (l).output), outputMenu (proc, l, 100 * (l + 1)));

    juce::Component::SafePointer<PIGTrackerAudioProcessorEditor> safe (this);
    m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&outputsButton), [safe] (int id)
    {
        if (safe == nullptr || id == 0) return;
        auto& p = safe->proc;
        if (id >= 100) p.setLaneOutput (id / 100 - 1, id % 100);
        else           p.separateOutputs (id == 1);
        bool own = false;
        for (int l = 0; l < p.numLanes(); ++l) own = own || p.lane (l).output > 0;
        safe->statusLabel.setText (own ? "Out 1-8 need their own tracks in your DAW" : "Everything on Main", juce::dontSendNotification);
        for (auto* s : safe->strips) s->repaint();
    });
}

void PIGTrackerAudioProcessorEditor::refreshEntrySettings()
{
    octSlider.setValue (proc.octave, juce::dontSendNotification);
    skipSlider.setValue (proc.editStep, juce::dontSendNotification);
}

void PIGTrackerAudioProcessorEditor::refreshPatternControls()
{
    const auto& pat = proc.pattern();
    patSlider.setRange (0, juce::jmax (1, (int) proc.song().patterns.size() - 1), 1);
    patSlider.setValue (proc.editPatternIndex(), juce::dontSendNotification);
    newPatButton.setEnabled ((int) proc.song().patterns.size() < pt::kMaxPatterns);
    clonePatButton.setEnabled ((int) proc.song().patterns.size() < pt::kMaxPatterns);
    trackerView.repaint();
    rollView.refresh();
    orderList.repaint();
    rpbSlider.setValue (pat.rowsPerBeat, juce::dontSendNotification);
    bpbSlider.setValue (pat.beatsPerBar, juce::dontSendNotification);
    lenSlider.setValue (pat.rows, juce::dontSendNotification);
    stepView.setPage (stepView.getPage());   // clamp to the new page count
    updatePageLabel();
    stepView.repaint();
}

void PIGTrackerAudioProcessorEditor::updatePageLabel()
{
    const auto& pat = proc.pattern();
    const int totalBars = (pat.rows + pat.rowsPerBar() - 1) / pat.rowsPerBar();
    const int first = stepView.getPage() * proc.barsVisible + 1;
    const int last  = juce::jmin (totalBars, first + proc.barsVisible - 1);
    pageLabel.setText ((first == last ? "Bar " + juce::String (first) : "Bars " + juce::String (first) + "-" + juce::String (last))
                           + "/" + juce::String (totalBars),
                       juce::dontSendNotification);
    prevPage.setEnabled (stepView.numPages() > 1);
    nextPage.setEnabled (stepView.numPages() > 1);
}

void PIGTrackerAudioProcessorEditor::timerCallback()
{
    if (playKeyHeld && ! juce::KeyPress::isKeyCurrentlyDown ('\\') && ! juce::KeyPress::isKeyCurrentlyDown ('|')) playKeyHeld = false;
    const bool sync = syncButton.getToggleState();
    playButton.setEnabled (! sync);
    bpmSlider.setEnabled (! sync);
    bpmLabel.setText (sync ? "Host " + juce::String (proc.shownBpm.load(), 1) + " BPM" : juce::String(),
                      juce::dontSendNotification);

    undoButton.setEnabled (proc.canUndo());
    redoButton.setEnabled (proc.canRedo());

    const int row = proc.playRow.load();
    const auto& pat = proc.pattern();
    posLabel.setText (row < 0 ? (! sync && proc.resumeRow() > 0 ? "Stopped at row " + juce::String (proc.resumeRow()).paddedLeft ('0', 2) : juce::String ("Stopped"))
                              : "Row " + juce::String (row).paddedLeft ('0', 2) + "/" + juce::String (pat.rows)
                                  + "  Bar " + juce::String (row / pat.rowsPerBar() + 1)
                                  + " Beat " + juce::String ((row % pat.rowsPerBar()) / pat.rowsPerBeat + 1),
                      juce::dontSendNotification);

    // Follow mode in song mode: show the pattern that's playing.
    if (followButton.getToggleState() && songModeButton.getToggleState())
        if (const int pp = proc.playPattern.load(); pp >= 0 && pp != proc.editPatternIndex())
        {
            proc.setEditPattern (pp);
            refreshPatternControls();
        }

    if (const auto v = proc.songVersion.load(); v != seenVersion)
    {
        seenVersion = v;
        refreshEntrySettings();
        setViewMode (proc.viewMode);
        zoomBox.setSelectedId (proc.barsVisible, juce::dontSendNotification);
        for (auto* s : strips) s->refresh();
        drumTab.setToggleState (proc.panelOpen, juce::dontSendNotification);
        if (panelHeight() != panelShown) fitPanel (panelShown); else drumPanel.refresh();
        refreshPatternControls();
    }

    drumPanel.tick();
    for (auto* s : strips) s->tick();

    // In the tracker the knobs follow the cursor.
    if (proc.viewMode == 1 && trackerView.getCursorLane() != trackerLane) { trackerLane = trackerView.getCursorLane(); selectLane (trackerLane); }
}

void PIGTrackerAudioProcessorEditor::paint (juce::Graphics& g)
{
    g.fillAll (C::background);
    g.setColour (C::panel);
    g.fillRect (getLocalBounds().removeFromTop (kTopH));

    if (proc.viewMode == 0 && ! strips.isEmpty())
    {
        // Little column captions above the lane knobs.
        g.setColour (C::dimText);
        g.setFont (juce::FontOptions (11.0f));
        juce::Rectangle<int> cap (0, kTopH + 4, kStripW - 4, StepView::kHeader);
        const int k = juce::jmin (38, strips[0]->getHeight() + 6);
        auto c = cap;
        for (auto* t : { "Vel", "Pan", "Vol" })
            g.drawText (t, c.removeFromRight (k), juce::Justification::centred);
        g.drawText ("Sound", cap.withTrimmedLeft (12), juce::Justification::centredLeft);
    }
}

void PIGTrackerAudioProcessorEditor::resized()
{
    auto r = getLocalBounds();
    auto top = r.removeFromTop (kTopH).reduced (8, 4);

    // Row 1: transport
    auto row1 = top.removeFromTop (30);
    playButton.setBounds (row1.removeFromLeft (70).reduced (0, 2));
    row1.removeFromLeft (8);
    syncButton.setBounds (row1.removeFromLeft (115));
    bpmSlider.setBounds (row1.removeFromLeft (130).reduced (0, 3));
    row1.removeFromLeft (8);
    songModeButton.setBounds (row1.removeFromLeft (105));
    bpmLabel.setBounds (row1.removeFromLeft (140));
    masterSlider.setBounds (row1.removeFromRight (130).reduced (0, 3));
    row1.removeFromRight (6);
    outputsButton.setBounds (row1.removeFromRight (72).reduced (0, 2));
    posLabel.setBounds (row1.reduced (4, 0));

    // Row 2: pattern shape and paging
    top.removeFromTop (4);
    auto row2 = top.removeFromTop (30);
    rpbLabel.setBounds (row2.removeFromLeft (70));
    rpbSlider.setBounds (row2.removeFromLeft (90).reduced (0, 2));
    bpbLabel.setBounds (row2.removeFromLeft (75));
    bpbSlider.setBounds (row2.removeFromLeft (90).reduced (0, 2));
    lenLabel.setBounds (row2.removeFromLeft (60));
    lenSlider.setBounds (row2.removeFromLeft (100).reduced (0, 2));
    row2.removeFromLeft (16);
    followButton.setBounds (row2.removeFromLeft (75));
    prevPage.setBounds (row2.removeFromLeft (30).reduced (0, 2));
    pageLabel.setBounds (row2.removeFromLeft (110));
    nextPage.setBounds (row2.removeFromLeft (30).reduced (0, 2));
    row2.removeFromLeft (8);
    zoomBox.setBounds (row2.removeFromLeft (110).reduced (0, 3));
    kitButton.setBounds (row2.removeFromRight (140).reduced (0, 2));
    statusLabel.setBounds (row2.reduced (8, 0));

    // Row 3: patterns, views, tracker entry
    top.removeFromTop (4);
    auto row3 = top.removeFromTop (30);
    stepTab.setBounds (row3.removeFromLeft (70).reduced (0, 2));
    trackerTab.setBounds (row3.removeFromLeft (70).reduced (0, 2));
    rollTab.setBounds (row3.removeFromLeft (80).reduced (0, 2));
    row3.removeFromLeft (8);
    patLabel.setBounds (row3.removeFromLeft (60));
    patSlider.setBounds (row3.removeFromLeft (90).reduced (0, 2));
    row3.removeFromLeft (6);
    newPatButton.setBounds (row3.removeFromLeft (55).reduced (0, 2));
    row3.removeFromLeft (4);
    clonePatButton.setBounds (row3.removeFromLeft (60).reduced (0, 2));
    row3.removeFromLeft (8);
    undoButton.setBounds (row3.removeFromLeft (52).reduced (0, 2));
    row3.removeFromLeft (4);
    redoButton.setBounds (row3.removeFromLeft (52).reduced (0, 2));
    octLabel.setBounds (row3.removeFromLeft (60));
    octSlider.setBounds (row3.removeFromLeft (80).reduced (0, 2));
    skipLabel.setBounds (row3.removeFromLeft (45));
    skipSlider.setBounds (row3.removeFromLeft (80).reduced (0, 2));
    drumTab.setBounds (row3.removeFromRight (110).reduced (0, 2));

    drumPanel.setBounds (r.removeFromBottom (panelShown));
    r.reduce (0, 4);

    // Tracker view: order list on the left, pattern on the right.
    {
        auto t = r;
        auto ord = t.removeFromLeft (kOrderW).withTrimmedLeft (4);
        auto buttons = ord.removeFromBottom (52);
        orderList.setBounds (ord.withTrimmedBottom (4));
        auto b1 = buttons.removeFromTop (26), b2 = buttons;
        ordInsButton.setBounds (b1.removeFromLeft (b1.getWidth() / 2).reduced (1));
        ordDelButton.setBounds (b1.reduced (1));
        ordMinusButton.setBounds (b2.removeFromLeft (b2.getWidth() / 2).reduced (1));
        ordPlusButton.setBounds (b2.reduced (1));
        trackerView.setBounds (t.withTrimmedLeft (6).withTrimmedRight (6));
    }

    rollView.setBounds (r.withTrimmedLeft (6).withTrimmedRight (6));

    // Step view: lane strips on the left, grid on the right.
    auto left = r.removeFromLeft (kStripW);
    stepView.setBounds (r.withTrimmedRight (6));

    left.removeFromTop (StepView::kHeader);
    const float lh = stepView.laneHeight();
    for (int i = 0; i < strips.size(); ++i)
        strips[i]->setBounds (left.getX(), left.getY() + (int) std::round (i * lh),
                              left.getWidth() - 4, (int) std::round ((i + 1) * lh) - (int) std::round (i * lh));
}
