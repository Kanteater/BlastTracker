// Tests Source/ItFile.h with small songs made here, so it needs no files.   Build and run: Tests/run_it_test.sh
//   ItTest                          the tests
//   ItTest write <folder>           saves the made-up songs there
//   ItTest list <file.it>           what is in a song
//   ItTest dump <file.it> <out>     everything as text (<out>.txt) and all audio as raw floats (<out>.f32), for run_it_test.sh to compare with itsample.py
#include "../Source/ItFile.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <memory>
#include <new>
#include <random>

using Bytes = std::vector<uint8_t>;
using namespace pt;

// Adds up the memory asked for, to prove that damaged files can't ask for absurd amounts.
static size_t asked = 0;
void* operator new (std::size_t n) { asked += n; if (void* p = std::malloc (n)) return p; throw std::bad_alloc(); }
void operator delete (void* p) noexcept { std::free (p); }
void operator delete (void* p, std::size_t) noexcept { std::free (p); }

static int failures = 0;
static void check (bool ok, const std::string& what)
{
    std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl;
    if (! ok) ++failures;
}

//==============================================================================
// Writing a song
static void put (Bytes& b, size_t at, uint32_t v, int n) { for (int i = 0; i < n; ++i) b[at + (size_t) i] = (uint8_t) (v >> (8 * i)); }
static void add (Bytes& b, uint32_t v, int n)            { b.resize (b.size() + (size_t) n); put (b, b.size() - (size_t) n, v, n); }
static void text (Bytes& b, size_t at, const std::string& s) { std::copy (s.begin(), s.end(), b.begin() + (long) at); }

// The packer. Unlike IT's it doesn't look for the smallest size: it changes the width at
// random, so that every width and every way of changing it gets used.
static void pack (Bytes& out, const std::vector<int>& x, bool wide, bool twice, std::mt19937& rng, bool tight)
{
    const int top = wide ? 17 : 9, half = wide ? 8 : 4;
    const uint32_t mask = wide ? 0xffff : 0xff;
    const size_t perBlock = wide ? 0x4000 : 0x8000;
    auto fits = [&] (int w, uint32_t d)   // can difference d be written w bits wide?
    {
        if (w == top) return true;
        const int s = d > mask / 2 ? (int) d - (int) mask - 1 : (int) d, lim = 1 << (w - 1);
        if (s < -lim || s >= lim) return false;
        const uint32_t v = (uint32_t) s & ((1u << w) - 1);
        if (w < 7) return v != 1u << (w - 1);
        const uint32_t edge = (mask >> (top - w)) - (uint32_t) half;
        return v <= edge || v > edge + 2u * (uint32_t) half;
    };
    for (size_t from = 0; from < x.size(); from += perBlock)
    {
        Bytes b; size_t bit = 0;
        auto bits = [&] (uint32_t v, int n) { for (int i = 0; i < n; ++i, ++bit) { if (bit % 8 == 0) b.push_back (0); b.back() = (uint8_t) (b.back() | (((v >> i) & 1) << (bit % 8))); } };
        int w = top; uint32_t a = 0, d1 = 0;
        for (size_t i = from; i < std::min (x.size(), from + perBlock); ++i)
        {
            const uint32_t now = (uint32_t) x[i] & mask, d = (now - a) & mask, v = twice ? (d - d1) & mask : d;
            a = now; d1 = d;
            std::vector<int> can;
            for (int k = 1; k <= top; ++k) if (fits (k, v)) can.push_back (k);
            int want = ! fits (w, v) || rng() % 4 == 0 ? can[rng() % can.size()] : w;
            if (tight) want = can.front();
            if (want != w)
            {
                const int c = want < w ? want : want - 1;
                if (w < 7)        { bits (1u << (w - 1), w); bits ((uint32_t) c - 1, wide ? 4 : 3); }
                else if (w < top) bits ((mask >> (top - w)) - (uint32_t) half + (uint32_t) c, w);
                else              bits ((1u << (top - 1)) | (uint32_t) (want - 1), top);
                w = want;
            }
            bits (v & ((1u << w) - 1), w);
        }
        add (out, (uint32_t) b.size(), 2);
        out.insert (out.end(), b.begin(), b.end());
    }
}

struct Smp
{
    std::string name; bool wide = false; int packed = 0;   // 0, 214 or 215
    std::vector<std::vector<int>> x;                       // one or two channels
    uint32_t rate = 8363; int convert = 1; int flags = 0; uint32_t loop[4] = {}; bool tight = false;
};
struct Ins { std::string name; std::array<it::Key, 120> keys {}; };
struct Note { int row, ch, mask, note = 0, ins = 0, vol = 0, fx = 0, param = 0; };   // mask as in the file
struct Pat { int rows; std::vector<Note> notes; };                                   // rows 0 = no pattern stored

static Bytes song (const std::vector<Smp>& smp, const std::vector<Ins>& ins, const std::vector<Pat>& pat, const Bytes& orders, unsigned seed)
{
    std::mt19937 rng (seed);
    Bytes b (0xc0);
    text (b, 0, "IMPM"); text (b, 4, "  Blast \x81" "ber alles ");   // 0x81 = u with dots
    b[0x1e] = 4; b[0x1f] = 16;
    put (b, 0x20, (uint32_t) orders.size(), 2); put (b, 0x22, (uint32_t) ins.size(), 2); put (b, 0x24, (uint32_t) smp.size(), 2); put (b, 0x26, (uint32_t) pat.size(), 2);
    put (b, 0x28, 0x0214, 2); put (b, 0x2a, 0x0214, 2); put (b, 0x2c, ins.empty() ? 9 : 13, 2); put (b, 0x2e, 4, 2);
    b[0x30] = 128; b[0x31] = 48; b[0x32] = 3; b[0x33] = 170;
    b.insert (b.end(), orders.begin(), orders.end());
    size_t table = b.size();
    b.resize (table + 4 * (ins.size() + smp.size() + pat.size()));
    for (auto& i : ins)
    {
        put (b, table, (uint32_t) b.size(), 4); table += 4;
        const size_t at = b.size(); b.resize (at + 554);
        text (b, at, "IMPI"); text (b, at + 4, "INS.ITI"); text (b, at + 0x20, i.name);
        for (size_t k = 0; k < 120; ++k) { b[at + 0x40 + 2 * k] = i.keys[k].note; b[at + 0x41 + 2 * k] = i.keys[k].sample; }
    }
    std::vector<size_t> heads;
    for (auto& s : smp)
    {
        put (b, table, (uint32_t) b.size(), 4); table += 4;
        const size_t at = b.size(); heads.push_back (at); b.resize (at + 0x50);
        text (b, at, "IMPS"); text (b, at + 4, "SAMPLE12.WAV"); text (b, at + 0x14, s.name);
        b[at + 0x11] = 60; b[at + 0x13] = 50; b[at + 0x2e] = (uint8_t) (s.convert | (s.packed == 215 ? 4 : 0));
        b[at + 0x12] = (uint8_t) (s.flags | (s.x.empty() ? 0 : 1) | (s.wide ? 2 : 0) | (s.x.size() == 2 ? 4 : 0) | (s.packed != 0 ? 8 : 0));
        put (b, at + 0x30, s.x.empty() ? 0 : (uint32_t) s.x[0].size(), 4);
        put (b, at + 0x34, s.loop[0], 4); put (b, at + 0x38, s.loop[1], 4); put (b, at + 0x3c, s.rate, 4); put (b, at + 0x40, s.loop[2], 4); put (b, at + 0x44, s.loop[3], 4);
    }
    for (auto& p : pat)
    {
        table += 4;
        if (p.rows == 0) continue;
        put (b, table - 4, (uint32_t) b.size(), 4);
        const size_t at = b.size(); b.resize (at + 8);
        std::array<int, 64> mask {}; size_t n = 0;
        for (int r = 0; r < p.rows; ++r)
        {
            for (; n < p.notes.size() && p.notes[n].row == r; ++n)
            {
                const auto& c = p.notes[n];
                const bool same = mask[(size_t) c.ch] == c.mask;   // the mask is only written when it changes
                b.push_back ((uint8_t) ((c.ch + 1) | (same ? 0 : 128)));
                if (! same) b.push_back ((uint8_t) (mask[(size_t) c.ch] = c.mask));
                if (c.mask & 1) b.push_back ((uint8_t) c.note);
                if (c.mask & 2) b.push_back ((uint8_t) c.ins);
                if (c.mask & 4) b.push_back ((uint8_t) c.vol);
                if (c.mask & 8) { b.push_back ((uint8_t) c.fx); b.push_back ((uint8_t) c.param); }
            }
            b.push_back (0);
        }
        put (b, at, (uint32_t) (b.size() - at - 8), 2); put (b, at + 2, (uint32_t) p.rows, 2);
    }
    for (size_t i = 0; i < smp.size(); ++i)
    {
        const auto& s = smp[i];
        put (b, heads[i] + 0x48, (uint32_t) b.size(), 4);
        for (auto& x : s.x)
        {
            if (s.packed != 0) { pack (b, x, s.wide, s.packed == 215, rng, s.tight); continue; }
            uint32_t before = 0;
            for (int v : x)
            {
                uint32_t u = (uint32_t) (v + ((s.convert & 1) ? 0 : s.wide ? 32768 : 128)); const uint32_t whole = u;
                if (s.convert & 4) u -= before;
                before = whole;
                if (s.convert & 2) u = ((u >> 8) & 0xff) | ((u & 0xff) << 8);
                add (b, u, s.wide ? 2 : 1);
            }
        }
    }
    return b;
}

// A decaying tone with some hiss, and full-scale jumps thrown in.
static std::vector<int> sound (int n, bool wide, unsigned seed)
{
    std::mt19937 rng (seed); std::vector<int> x ((size_t) n); const double full = wide ? 32767 : 127;
    for (int i = 0; i < n; ++i)
    {
        const double e = std::exp (-4.0 * i / n);
        x[(size_t) i] = (int) std::lround (full * e * (0.9 * std::sin (i * 0.05) + 0.1 * ((int) (rng() % 201) - 100) / 100.0));
        if (rng() % 500 == 0) x[(size_t) i] = rng() % 2 ? (int) full : - (int) full - 1;
    }
    return x;
}

// Every kind of sample; the same notes with instruments or without.
static std::vector<Smp> allSamples()
{
    std::vector<Smp> v;
    unsigned seed = 1;
    for (bool wide : { false, true })
        for (int packed : { 0, 214, 215 })
            for (int ch : { 1, 2 })
            {
                Smp s; s.wide = wide; s.packed = packed; s.rate = 11025 + 1000 * seed;
                s.name = std::string (wide ? "16" : "8") + " bit " + (ch == 2 ? "stereo " : "mono ") + std::to_string (packed);
                for (int c = 0; c < ch; ++c) s.x.push_back (sound (packed != 0 ? 40000 : 900, wide, seed * 10 + (unsigned) c));   // 40000 needs two or three blocks
                s.flags = 0x10 | 0x20 | 0x80; s.loop[0] = 100; s.loop[1] = 800; s.loop[2] = 5; s.loop[3] = 99999999;
                v.push_back (s); ++seed;
            }
    Smp s; s.name = "unsigned 8"; s.convert = 0; s.x = { sound (700, false, 90) }; v.push_back (s);
    s.name = "unsigned 16"; s.wide = true; s.x = { sound (700, true, 91) }; v.push_back (s);
    s.name = "delta 16"; s.convert = 5; v.push_back (s);
    s.name = "delta 8 stereo"; s.wide = false; s.x = { sound (700, false, 92), sound (700, false, 93) }; v.push_back (s);
    s.name = "big end first"; s.wide = true; s.convert = 3; s.x = { sound (700, true, 94) }; v.push_back (s);
    s = Smp(); s.name = "nothing in it"; v.push_back (s);
    s = Smp(); s.name = "silence, tight"; s.packed = 214; s.tight = true; s.x = { std::vector<int> (40000, 0) }; v.push_back (s);
    s = Smp(); s.name = "tight 16"; s.packed = 215; s.tight = s.wide = true; s.x = { sound (20000, true, 95) }; v.push_back (s);
    return v;
}
static const std::vector<Pat> pats {
    { 64, { { 0, 0, 15, 60, 1, 64, 17, 0x42 }, { 0, 63, 3, 48, 2 }, { 4, 0, 0xf0 }, { 5, 0, 1, 254 }, { 6, 0, 1, 255 }, { 7, 0, 1, 200 }, { 8, 0, 4, 0, 0, 193 }, { 9, 0, 0x10 }, { 63, 63, 0x30 } } },
    { 0, {} },
    { 200, { { 0, 5, 3, 72, 1 }, { 1, 5, 1, 72 }, { 2, 5, 0x10 }, { 199, 5, 3, 62, 3 } } },
    { 1, { { 0, 0, 8, 0, 0, 0, 19, 0xd2 } } } };
static const Bytes orders { 0, 254, 2, 1, 3, 255 };

static std::vector<Ins> someInstruments()
{
    std::vector<Ins> v (3);
    for (size_t k = 0; k < 120; ++k) { v[0].keys[k] = { (uint8_t) k, 1 }; v[1].keys[k] = { 57, 2 }; v[2].keys[k] = { (uint8_t) k, 0 }; }
    v[0].keys[72] = { 65, 7 }; v[0].name = "drums"; v[1].name = "one pitch"; v[2].name = "silent";
    return v;
}

//==============================================================================
// What must hold for any song it hands out, damaged or not.
static const char* unsound (const it::Result& r, size_t fileSize)
{
    if (! r.ok()) return r.song.samples.empty() && r.song.patterns.empty() ? nullptr : "an error with a song in it";
    size_t values = 0;
    for (auto& s : r.song.samples)
    {
        if (s.audio.size() > 2) return "too many channels";
        for (auto& c : s.audio)
        {
            values += c.size();
            if ((int) c.size() != s.frames()) return "channels of different length";
            for (float v : c) if (! (v >= -1.0f && v <= 1.0f)) return "audio out of range";
        }
        for (auto& l : { s.loop, s.sustainLoop }) if (l.on ? l.start >= l.end || (int64_t) l.end > s.frames() : l.end != 0) return "a loop outside the audio";
        if (s.rate == 0 || s.volume > 64 || s.globalVolume > 64) return "a rate or volume out of range";
    }
    if (values > 2 * (fileSize * 16 + (1u << 20))) return "too much audio";
    for (auto& p : r.song.patterns) if (p.rows < 1 || p.rows > 200 || p.cells.size() != (size_t) p.rows * 64) return "a pattern of the wrong size";
    const auto u = it::usage (r.song);
    if (u.size() != r.song.samples.size()) return "usage of the wrong size";
    for (auto& k : u) if (k.note < 0 || k.note > 119 || k.noteHits > k.hits || ! (k.rate > 0)) return "usage out of range";
    return nullptr;
}

// Reads from a block of memory of exactly the right size, so the address checker sees any step past its end.
static it::Result readExact (const Bytes& b, size_t n)
{
    std::unique_ptr<uint8_t[]> d (new uint8_t[n]);
    std::copy (b.begin(), b.begin() + (long) n, d.get());
    return it::read (d.get(), n);
}

struct Worst { double ms = 0; size_t memory = 0; int read = 0, refused = 0; std::string bad; };
static void tryOne (const Bytes& b, size_t n, Worst& w)
{
    const size_t before = asked;
    const auto t0 = std::chrono::steady_clock::now();
    const auto r = readExact (b, n);
    w.ms = std::max (w.ms, std::chrono::duration<double, std::milli> (std::chrono::steady_clock::now() - t0).count());
    w.memory = std::max (w.memory, asked - before);
    ++(r.ok() ? w.read : w.refused);
    if (const char* why = unsound (r, n)) w.bad = why;
}
static std::string tell (const Worst& w)
{
    char t[200]; std::snprintf (t, sizeof t, " (%d read, %d refused; worst %.0f ms, %.1f MB asked for)", w.read, w.refused, w.ms, (double) w.memory / 1048576.0);
    return t + (w.bad.empty() ? std::string() : ": " + w.bad);
}

static bool sameAudio (const it::Sample& s, const Smp& m)
{
    if (s.audio.size() != m.x.size()) return false;
    for (size_t c = 0; c < m.x.size(); ++c)
    {
        if (s.audio[c].size() != m.x[c].size()) return false;
        for (size_t i = 0; i < m.x[c].size(); ++i) if (s.audio[c][i] != (float) m.x[c][i] / (m.wide ? 32768.0f : 128.0f)) return false;
    }
    return true;
}

static int tests()
{
    const auto smp = allSamples();
    const auto ins = someInstruments();
    const auto withIns = song (smp, ins, pats, orders, 7), noIns = song (smp, {}, pats, orders, 8);

    // The song
    const auto r = readExact (withIns, withIns.size());
    check (r.ok() && r.song.warnings.empty(), "a song reads without complaints " + r.error);
    if (! r.ok()) return 1;
    const auto& s = r.song;
    check (s.title == "Blast \xc3\xbc" "ber alles" && s.speed == 3 && s.tempo == 170 && s.rowsPerBeat == 4 && s.rowsPerBar == 16 && s.orders == orders && s.instrumentMode() && s.linearSlides(), "title (DOS letters too), speed, tempo, highlights, orders, flags");
    { auto b = withIns; b[0x2e] = 0; const auto q = readExact (b, b.size()); check (q.ok() && q.song.rowsPerBeat == 0 && q.song.rowsPerBar == 0, "highlights are left out when the file doesn't mark them as valid"); }

    // Samples
    for (size_t i = 0; i < smp.size(); ++i) check (s.samples[i].problem.empty() && s.samples[i].name == smp[i].name && s.samples[i].rate == smp[i].rate && sameAudio (s.samples[i], smp[i]), "sample: " + smp[i].name);
    { const auto& a = s.samples[1]; check (a.stereo && ! a.wide && ! a.packed && a.fileName == "SAMPLE12.WAV" && a.volume == 50 && a.globalVolume == 60 && a.length == 900, "sample settings");
      check (a.loop.on && ! a.loop.pingPong && a.loop.start == 100 && a.loop.end == 800 && a.sustainLoop.on && a.sustainLoop.pingPong && a.sustainLoop.start == 5 && a.sustainLoop.end == 900, "loops; one that runs past the end is cut to it"); }
    bool same = true; const auto n = readExact (noIns, noIns.size());
    for (size_t i = 0; i < smp.size(); ++i) same = same && sameAudio (n.song.samples[i], smp[i]);
    check (n.ok() && same && ! n.song.instrumentMode() && n.song.instruments.empty(), "the same samples packed another way, sample mode");

    // Packing, many times over: every width of both kinds, odd lengths, block borders
    {
        std::mt19937 rng (3); int bad = 0, count = 0;
        for (int len : { 1, 2, 3, 100, 16383, 16384, 16385, 32768, 32769 })
            for (int k = 0; k < 12; ++k, ++count)
            {
                Smp m; m.wide = k & 1; m.packed = k & 2 ? 215 : 214; m.tight = k % 3 == 0;
                m.x = { sound (len, m.wide, rng()) };
                if (k > 7) for (auto& v : m.x[0]) v = m.wide ? (int) (rng() & 0xffff) - 32768 : (int) (rng() & 0xff) - 128;   // pure noise
                const auto b = song ({ m }, {}, {}, {}, rng());
                const auto q = readExact (b, b.size());
                if (! q.ok() || ! q.song.samples[0].problem.empty() || ! sameAudio (q.song.samples[0], m)) ++bad;
            }
        check (bad == 0, std::to_string (count) + " more packed samples come back exactly (" + std::to_string (bad) + " wrong)");
    }

    // Patterns
    auto is = [] (const it::Cell& c, int note, int in, int vol, int fx, int param) { return c.note == note && c.instrument == in && c.volume == vol && c.effect == fx && c.param == param; };
    const auto& p = s.patterns;
    check (p.size() == 4 && p[0].rows == 64 && p[1].rows == 64 && p[2].rows == 200 && p[3].rows == 1, "patterns of 64, 200 and 1 rows, and an empty one");
    check (is (p[0].at (0, 0), 60, 1, 64, 17, 0x42) && is (p[0].at (0, 63), 48, 2, -1, 0, 0) && is (p[0].at (4, 0), 60, 1, 64, 17, 0x42) && is (p[0].at (63, 63), 48, 2, -1, 0, 0), "cells, and cells that repeat the last one of their channel");
    check (p[0].at (5, 0).note == it::kNoteCut && p[0].at (6, 0).note == it::kNoteOff && p[0].at (7, 0).note == 200 && p[0].at (8, 0).volume == 193 && p[0].at (9, 0).note == 200 && is (p[3].at (0, 0), -1, 0, -1, 19, 0xd2), "cut, off, fade, volume column, effect alone");
    check (std::all_of (p[1].cells.begin(), p[1].cells.end(), [] (const it::Cell& c) { return c.isEmpty(); }), "the pattern that isn't stored is empty");

    // Instruments, and which note a sample sounds at
    check (s.instruments.size() == 3 && s.instruments[0].name == "drums" && s.instruments[0].keys[72].note == 65 && s.instruments[0].keys[72].sample == 7, "instruments and their key tables");
    const auto u = it::usage (s), v = it::usage (n.song);
    check (u[0].note == 60 && u[0].hits == 2 && u[0].rate == s.samples[0].rate && u[1].note == 57 && u[1].hits == 2 && u[6].note == 65 && u[6].hits == 3 && u[2].hits == 0 && u[2].note == 60, "usage through the key tables");
    check (std::abs (u[6].rate - s.samples[6].rate * 1.3348398541700344) < 1e-6, "the rate at F-5 is a fourth up: " + std::to_string (u[6].rate) + " Hz");
    check (v[0].note == 72 && v[0].noteHits == 3 && v[0].hits == 5 && v[0].rate == 2.0 * n.song.samples[0].rate && v[1].note == 48 && v[2].note == 62 && v[2].hits == 1, "usage in sample mode");

    // Files that aren't songs
    const uint8_t junk[8] = { 'R', 'I', 'F', 'F', 1, 2, 3, 4 };
    check (! it::read (nullptr, 0).ok() && ! it::read (junk, 8).ok() && ! it::read (withIns.data(), 100).ok(), "nothing, a file of another kind and a stump are refused: " + it::read (junk, 8).error);
    auto one = [] (uint8_t flags, uint32_t length, uint32_t pointer) { Smp m; m.name = "x"; m.x = { { 1, 2, 3, 4 } }; auto b = song ({ m }, {}, {}, {}, 1); const size_t at = 0xc0 + 4; b[at + 0x12] = flags; put (b, at + 0x30, length, 4); if (pointer != 0) put (b, at + 0x48, pointer, 4); return b; };
    for (int f : { 1, 3, 5, 7, 9, 11, 13, 15 }) for (uint32_t len : { 5u, 0x7fffffffu, 0xffffffffu }) for (uint32_t at : { 0u, 4u, 0x7fffffffu, 0xfffffffeu, 0xffffffffu })
    {
        const auto b = one ((uint8_t) f, len, at); Worst w; tryOne (b, b.size(), w);
        if (! w.bad.empty() || w.memory > (1u << 20)) check (false, "a sample that claims " + std::to_string (len) + " values" + tell (w));
    }
    { const auto b = one (1, 1000, 0); const auto q = readExact (b, b.size()); check (q.ok() && q.song.samples[0].frames() == 4 && ! q.song.samples[0].problem.empty(), "a sample that is cut short keeps what is there: " + q.song.samples[0].problem); }

    // Small songs, cut at every length and damaged at random
    std::vector<Smp> little;
    for (bool wide : { false, true }) for (int packed : { 0, 214, 215 }) { Smp m; m.wide = wide; m.packed = packed; m.name = "little"; m.x = { sound (60, wide, 5), sound (60, wide, 6) }; m.flags = 0x30; m.loop[1] = m.loop[3] = 60; little.push_back (m); }
    std::vector<Pat> littlePats { { 8, pats[0].notes } }; littlePats[0].notes.resize (6); littlePats.push_back (pats[2]);
    const Bytes small[2] = { song (little, { ins[0] }, littlePats, orders, 1), song (little, {}, littlePats, orders, 2) };
    Worst cut, flipped, big;
    for (auto& b : small) for (size_t len = 0; len <= b.size(); ++len) tryOne (b, len, cut);
    check (cut.bad.empty(), "songs cut off at every length" + tell (cut));
    std::mt19937 rng (99);
    for (int k = 0; k < 12000; ++k)
    {
        auto b = small[k & 1]; const size_t head = 0xc0 + orders.size() + 60;
        for (unsigned c = 1 + rng() % 12; c > 0; --c)
        {
            const size_t at = rng() % (rng() % 3 == 0 ? head : b.size());
            static const uint8_t nasty[] = { 0, 1, 0x7f, 0x80, 0xff };
            b[at] = rng() % 2 ? nasty[rng() % 5] : (uint8_t) (b[at] ^ (1u << (rng() % 8)));
        }
        if (rng() % 10 == 0) b.resize (rng() % (b.size() + 1));
        tryOne (b, b.size(), flipped);
    }
    check (flipped.bad.empty(), "12000 randomly damaged songs" + tell (flipped));
    for (int k = 0; k < 60; ++k)
    {
        auto b = k & 1 ? withIns : noIns;
        for (int c = 0; c < 200; ++c) b[rng() % b.size()] = (uint8_t) rng();
        for (int c = 0; c < 6; ++c) b[rng() % 0x400 + 0x4] = (uint8_t) rng();
        tryOne (b, b.size(), big);
    }
    check (big.bad.empty(), "60 bigger ones" + tell (big));

    // Thousands of samples and patterns that all point at the same place
    {
        Worst w; Smp m; m.packed = 214; m.tight = true; m.x = { std::vector<int> (300000, 0) };
        auto b = song ({ m }, {}, { { 200, {} } }, {}, 1);
        const uint32_t h = it::detail::Bytes { b.data(), b.size() }.u32 (0xc0), q = it::detail::Bytes { b.data(), b.size() }.u32 (0xc4);
        Bytes many (0xc0); std::copy (b.begin(), b.begin() + 0xc0, many.begin()); put (many, 0x24, 4000, 2); put (many, 0x26, 65535, 2);
        const uint32_t shift = 4 * 4000 + 4 * 65535 - 8;
        for (int i = 0; i < 4000; ++i) add (many, h + shift, 4);
        for (int i = 0; i < 65535; ++i) add (many, q + shift, 4);
        many.insert (many.end(), b.begin() + 0xc8, b.end());
        const size_t at = h + shift; put (many, at + 0x48, it::detail::Bytes { many.data(), many.size() }.u32 (at + 0x48) + shift, 4);
        const auto res = readExact (many, many.size()); int whole = 0; for (auto& x : res.song.samples) if (x.problem.empty() && x.frames() == 300000) ++whole;
        tryOne (many, many.size(), w);
        check (res.ok() && w.bad.empty() && whole > 0 && whole < 4000 && res.song.patterns.size() == 256 && w.memory < (200u << 20), "4000 samples and 65535 patterns that share one place: " + std::to_string (whole) + " samples read, the rest turned down" + tell (w));
    }
    std::cout << (failures == 0 ? "All good" : std::to_string (failures) + " FAILED") << std::endl;
    return failures == 0 ? 0 : 1;
}

//==============================================================================
static Bytes load (const char* path) { std::ifstream f (path, std::ios::binary); return Bytes (std::istreambuf_iterator<char> (f), {}); }

static it::Result read (const char* path) { const auto b = load (path); return it::read (b.data(), b.size()); }

static int list (const char* path)
{
    const auto r = read (path); const auto& s = r.song;
    if (! r.ok()) { std::cout << path << ": " << r.error << "\n"; return 1; }
    std::cout << s.title << ": " << s.patterns.size() << " patterns, " << s.orders.size() << " orders, speed " << s.speed << ", tempo " << s.tempo << ", " << (s.instrumentMode() ? "instruments" : "sample mode") << "\n";
    for (auto& w : s.warnings) std::cout << "  " << w << "\n";
    const auto u = it::usage (s);
    for (size_t i = 0; i < s.samples.size(); ++i)
    {
        const auto& x = s.samples[i];
        std::printf ("%3d %-26s %7d at %u Hz, %d bit%s%s%s; %d hits, %d at note %d = %.0f Hz %s\n", (int) i + 1, x.name.c_str(), x.frames(), x.rate, x.wide ? 16 : 8, x.stereo ? ", stereo" : "", x.packed ? ", packed" : "", x.loop.on ? ", loop" : "", u[i].hits, u[i].noteHits, u[i].note, u[i].rate, x.problem.c_str());
    }
    return 0;
}

static int dump (const char* path, const std::string& out)
{
    const auto r = read (path); const auto& s = r.song;
    if (! r.ok()) { std::cout << path << ": " << r.error << "\n"; return 1; }
    std::ofstream t (out + ".txt"), a (out + ".f32", std::ios::binary);
    const auto u = it::usage (s);
    for (size_t i = 0; i < s.samples.size(); ++i)
    {
        const auto& x = s.samples[i];
        t << "S\t" << i + 1 << "\t" << x.name << "\t" << x.fileName << "\t" << x.length << "\t" << x.frames() << "\t" << x.audio.size() << "\t" << x.rate << "\t" << x.volume << "\t" << x.globalVolume << "\t" << u[i].note << "\t" << u[i].noteHits << "\t" << u[i].hits << "\t" << x.problem << "\n";
        for (auto& c : x.audio) a.write (reinterpret_cast<const char*> (c.data()), (std::streamsize) (c.size() * sizeof (float)));
    }
    return 0;
}

int main (int argc, char** argv)
{
    const std::string what = argc > 1 ? argv[1] : "";
    if (what == "list" && argc > 2) return list (argv[2]);
    if (what == "dump" && argc > 3) return dump (argv[2], argv[3]);
    if (what == "write" && argc > 2)
    {
        for (int k = 0; k < 2; ++k)
        {
            const auto b = song (allSamples(), k == 0 ? someInstruments() : std::vector<Ins>(), pats, orders, 7u + (unsigned) k);
            std::ofstream (std::string (argv[2]) + (k == 0 ? "/instruments.it" : "/samples.it"), std::ios::binary).write (reinterpret_cast<const char*> (b.data()), (std::streamsize) b.size());
        }
        return 0;
    }
    return tests();
}
