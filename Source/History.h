#pragma once

// Undo and redo for the song: patterns, their length and grid, and the order list.
// Every state keeps the patterns it shares with the state before it, so a long
// history stays small. Used on the message thread only.

#include <JuceHeader.h>
#include <memory>
#include <vector>
#include "Pattern.h"

namespace pt
{
class History
{
public:
    struct State
    {
        std::vector<std::shared_ptr<const Pattern>> patterns;
        std::vector<int> order;
        int speed = kDefaultSpeed;
        int edited = 0;          // the pattern the change was made in
    };

    static constexpr size_t kMost = 500;

    // Start over: a project was opened.
    void reset (const Song& s, int edited)
    {
        past.clear(); future.clear(); open = false;
        now = {};
        for (const auto& p : s.patterns) now.patterns.push_back (std::make_shared<const Pattern> (p));
        now.order = s.order; now.speed = s.speed; now.edited = edited;
    }

    // The song was changed. which: the pattern that is different, or -1 if only the order list is.
    void changed (const Song& s, int which)
    {
        State next = now;
        next.patterns.resize (s.patterns.size());
        for (int i = 0; i < (int) s.patterns.size(); ++i)
            if (i == which || next.patterns[(size_t) i] == nullptr)
                next.patterns[(size_t) i] = std::make_shared<const Pattern> (s.patterns[(size_t) i]);
        next.order = s.order; next.speed = s.speed;
        if (which >= 0) next.edited = which;

        if (! (gesture && open)) past.push_back (std::move (now));      // one drag of the mouse is one step
        if (past.size() > kMost) past.erase (past.begin());
        open = gesture;
        now = std::move (next);
        future.clear();
    }

    void beginGesture() { gesture = true;  open = false; }
    void endGesture()
    {
        if (open && ! past.empty() && same (now, past.back()))          // dragged away and back: nothing to undo
        {
            now = std::move (past.back());
            past.pop_back();
        }
        gesture = false; open = false;
    }

    bool canUndo() const { return ! past.empty(); }
    bool canRedo() const { return ! future.empty(); }

    // Both return the pattern to show, the one that changed.
    int undo()
    {
        const int e = now.edited;
        future.push_back (std::move (now)); now = std::move (past.back()); past.pop_back(); open = false;
        return e < (int) now.patterns.size() ? e : now.edited;
    }
    int redo()
    {
        past.push_back (std::move (now)); now = std::move (future.back()); future.pop_back(); open = false;
        return now.edited;
    }

    Song song() const
    {
        Song s;
        s.patterns.clear();                       // keeps the room it reserved
        for (const auto& p : now.patterns) s.patterns.push_back (*p);
        s.order = now.order; s.speed = now.speed;
        return s;
    }

private:
    static bool same (const State& a, const State& b)
    {
        if (a.order != b.order || a.speed != b.speed || a.patterns.size() != b.patterns.size()) return false;
        for (size_t i = 0; i < a.patterns.size(); ++i)
            if (a.patterns[i] != b.patterns[i] && ! (*a.patterns[i] == *b.patterns[i])) return false;
        return true;
    }

    State now;
    std::vector<State> past, future;
    bool gesture = false, open = false;           // open: this gesture already has its step
};
} // namespace pt
