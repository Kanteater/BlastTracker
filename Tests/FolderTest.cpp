// Sorting drums into folders. Tests/run_folder_test.sh copies the drums to a test folder first ($BLASTTRACKER_DRUMS).
#include <CoreFoundation/CoreFoundation.h>
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"

static int failures = 0;
static void check (bool ok, const juce::String& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }
static void messages (double seconds) { CFRunLoopRunInMode (kCFRunLoopDefaultMode, seconds, false); }

static juce::StringArray lines (const juce::PopupMenu& m, const juce::String& indent = {})
{
    juce::StringArray o;
    for (juce::PopupMenu::MenuItemIterator i (m); i.next();)
    {
        const auto& t = i.getItem();
        if (t.isSeparator) continue;
        o.add (indent + (t.isTicked ? "* " : "") + t.text + (t.subMenu != nullptr ? " >" : ""));
        if (t.subMenu != nullptr) o.addArray (lines (*t.subMenu, indent + "    "));
    }
    return o;
}

int main()
{
    namespace D = pt::drumfile;
    juce::ScopedJuceInitialiser_GUI init;
    check (juce::SystemStats::getEnvironmentVariable ("BLASTTRACKER_DRUMS", {}).isNotEmpty(), "working on a copy");
    if (failures) return 1;
    const auto home = D::folder(); const int count = D::all (home).size();
    check (count >= 6 && D::folders (home).isEmpty(), juce::String (count) + " drums, no folders yet");

    auto heap = std::make_unique<PIGTrackerAudioProcessor>(); auto& p = *heap; p.setPlayConfigDetails (0, 2, 48000, 512); p.prepareToPlay (48000, 512);
    auto file = [&] (const char* n) { return home.getChildFile (juce::String (n) + D::kExtension); };
    const auto kick = file ("Kick, Rock"), kick2 = file ("Kick, SM Drums"), snare = file ("Snare, Unruly"), snare2 = file ("Snare, SM Drums");
    check (p.loadLaneDrum (0, kick) && p.loadLaneDrum (1, snare) && p.loadLaneDrum (2, kick), "drums load");
    const auto text = p.lane (0).drum->text;

    // Moving
    const auto kicks = home.getChildFile ("Kicks"), snares = home.getChildFile ("Snares"), metal = snares.getChildFile ("Metal");
    check (p.moveLaneDrum (0, kicks).isEmpty() && ! kick.exists() && kicks.getChildFile (kick.getFileName()).loadFileAsString() == text, "a drum moves to a new folder, unchanged");
    check (p.lane (0).drum->file == p.lane (2).drum->file && p.lane (2).drum->file.existsAsFile(), "another lane with the same drum follows");
    check (p.moveLaneDrum (1, metal).isEmpty() && metal.getChildFile (snare.getFileName()).existsAsFile(), "a folder in a folder");
    check (D::all (home).size() == count, "no drum lost");
    kicks.getChildFile (kick.getFileName()).copyFileTo (kick); p.loadLaneDrum (3, kick);
    const auto error = p.moveLaneDrum (3, kicks); check (error.isNotEmpty() && kick.existsAsFile(), "never over another drum: " + error); kick.deleteFile();

    // Menus
    { p.loadLaneDrum (3, kick2); p.moveLaneDrum (3, kicks); p.loadLaneDrum (3, snare2); p.moveLaneDrum (3, snares); }
    home.getChildFile ("Empty one").createDirectory(); home.getChildFile (".hidden").createDirectory();
    juce::PopupMenu m; const auto files = DrumPanel::addDrums (m, p, 1, 1000); const auto text1 = lines (m);
    std::cout << "      " << text1.joinIntoString ("\n      ") << std::endl;
    check (files.size() == count && text1.contains ("* Snares >") && text1.contains ("    * Metal >") && text1.contains ("        * Snare, Unruly") && text1.contains ("Kicks >"), "the menu has the folders, and ticks lead to the drum in use");
    bool right = true; int n = 0;
    std::function<void (const juce::PopupMenu&)> walk = [&] (const juce::PopupMenu& q) { for (juce::PopupMenu::MenuItemIterator i (q); i.next();) { const auto& t = i.getItem(); if (t.subMenu != nullptr) walk (*t.subMenu); else if (t.itemID >= 1000) { ++n; right = right && files[t.itemID - 1000].getFileNameWithoutExtension() == t.text; } } };
    walk (m); check (right && n == count, "every item loads the drum it names");
    juce::PopupMenu mv; const auto places = DrumPanel::addPlaces (mv, metal, 100); const auto text2 = lines (mv);
    std::cout << "      " << text2.joinIntoString ("\n      ") << std::endl;
    check (places.size() == 5 && text2.contains ("* Snares / Metal") && text2.contains ("Empty one") && ! text2.joinIntoString ("").contains ("hidden"), "every folder can be moved to, empty ones too");

    // Next and previous
    p.loadLaneDrum (0, kicks.getChildFile (kick.getFileName())); juce::StringArray seen;
    for (int i = 0; i < 4; ++i) { p.stepLaneDrum (0, 1); seen.addIfNotAlreadyThere (p.lane (0).name); }
    check (seen.size() == 2, "< and > stay in the folder: " + seen.joinIntoString (", "));

    // Moved and renamed in Finder
    const auto away = home.getChildFile ("Empty one").getChildFile (snare.getFileName()); metal.getChildFile (snare.getFileName()).moveFileTo (away);
    check (p.laneDrumFile (1) == away, "a drum moved in Finder is found again");
    const auto renamed = away.getSiblingFile (juce::String ("Big one") + D::kExtension); away.moveFileTo (renamed);
    check (! p.laneDrumFile (1).existsAsFile() && p.lane (1).playingDrum() != nullptr, "a renamed one can't be, but the lane keeps playing it");
    check (p.loadLaneDrum (1, renamed) && p.lane (1).name == "Big one", "a drum is called what its file is called");
    juce::MemoryBlock mb; p.getStateInformation (mb);
    { auto q = std::make_unique<PIGTrackerAudioProcessor>(); q->setStateInformation (mb.getData(), (int) mb.getSize()); check (q->lane (1).name == "Big one" && q->laneDrumFile (1) == renamed && q->lane (0).drum != nullptr && q->lane (0).drum->text == p.lane (0).drum->text, "names and places come back with the project"); }
    check (D::folderFor ("even snare") == snares && D::folderFor ("muffled kick") == kicks && D::folderFor ("open hat") == (home.getChildFile ("Hats").isDirectory() ? home.getChildFile ("Hats") : home), "new drums go to Kicks, Snares and Hats, or to the top if there is no such folder");
    check (D::folderFor ("tom") == (home.getChildFile ("Toms").isDirectory() ? home.getChildFile ("Toms") : home), "toms go to Toms, or to the top");

    // The question for a new folder
    {
        p.panelOpen = true; p.selectedLane = 3; std::unique_ptr<juce::AudioProcessorEditor> ed (p.createEditor()); ed->resized();
        std::function<DrumPanel* (juce::Component*)> panelIn = [&] (juce::Component* c) -> DrumPanel* { if (auto* d = dynamic_cast<DrumPanel*> (c)) return d; for (auto* k : c->getChildren()) if (auto* d = panelIn (k)) return d; return nullptr; };
        auto askNow = [&] (const char* name, int button) -> bool
        {
            panelIn (ed.get())->askForFolder(); Question* w = nullptr; for (auto* c : ed->getChildren()) if (auto* a = dynamic_cast<Question*> (c); a != nullptr && a->isVisible()) w = a;
            if (w == nullptr) return false;
            w->text.setText (name);
            if (button == 1) { const auto f = home.getSiblingFile ("folder_ask.png"); f.deleteFile(); juce::FileOutputStream os (f); juce::PNGImageFormat().writeImageToStream (ed->createComponentSnapshot (ed->getLocalBounds(), true, 1.0f), os); }
            (button == 1 ? w->ok : w->cancel).onClick(); messages (.2); return ! w->isVisible();
        };
        check (askNow ("Nope", 0) && ! home.getChildFile ("Nope").exists(), "Cancel makes nothing");
        check (askNow ("Weird / stuff", 1) && p.laneDrumFile (3).getParentDirectory().getParentDirectory() == home && p.laneDrumFile (3).getParentDirectory() != snares, "a typed folder is made and the drum moved: " + p.laneDrumFile (3).getParentDirectory().getFileName());
        panelIn (ed.get())->askForFolder(); ed.reset(); messages (.3); check (true, "closing the window during the question is harmless");
    }
    check (D::all (home).size() == count, "still " + juce::String (count) + " drums");
    std::cout << (failures == 0 ? "ALL PASSED" : "FAILURES: " + std::to_string (failures)) << std::endl;
    return failures;
}
