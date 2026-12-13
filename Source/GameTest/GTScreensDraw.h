#pragma once

#include "GTScreensPen.h"

/** What the old chip shows over the whole screen. */
enum class EGTChip : uint8
{
	Boot,		// 10 s on black
	Memory,		// on black, as long as Lily's recording: about 14 s
	Notice,		// 5 s over the game: update 9.0 is not for him
	Breach		// over the game, from 21:00: the attack, the two refusals, and the question while the Warden speaks
};

/** What the Safety Office is sending. */
enum class EGTCast : uint8
{
	Ident,		// 6 s, the emblem
	Vigil,		// holding picture: the clock and the count of the city
	Address,	// the official speaks
	Standby,	// he waits for nine o'clock, looking at us
	Incident	// one still. Nothing moves in it
};

struct FGTCast
{
	EGTCast Show = EGTCast::Vigil;
	float Time = 0.f;			// since this show began
	float Air = 0.f;			// since the channel began: the ticker and slow motion run on this
	float ToNine = 1200.f;		// seconds until 21:00
	int32 Speech = 1;			// which of his three lines, O01 to O03: picks the words beside him
	FGTVoice Voice;				// on the clock of Time
};

namespace GTScreens
{
	// Moments a director has to meet, in seconds of their own part.
	constexpr float BootSeconds = 10.f, NoticeSeconds = 5.f;
	constexpr float FirstRefusal = 4.9f, SecondRefusal = 6.7f, QuestionFrom = 9.6f;
	/** The part of Lily's recording that is gone, as fractions of its length. The sound should drop out here too. */
	constexpr float LostFrom = 0.43f, LostTo = 0.50f;
	/** Where in it she says it is an order, and salutes. */
	constexpr float OrderFrom = 0.76f;
	/** The memory lasts as long as she talks, and a moment after. */
	inline float MemorySeconds(const FGTVoice& Voice) { return Voice.Delay + Voice.Seconds + 0.85f; }

	// ---- The one place to change the name on the title card. PLACEHOLDER until the game has a name.
	inline const TCHAR* Title() { return TEXT("CRADLE"); }

	/** Voice: Lily for Memory, the Warden for Breach. Others ignore it. */
	void DrawChip(FGTPen& Pen, EGTChip Part, float Time, const FGTVoice& Voice);
	void DrawSubtitle(FGTPen& Pen, const FString& Who, const FString& Line, float Time, float Seconds);
	/** 6.5 s on black. Alpha below 1 lets a scene show through its ground. */
	void DrawTitle(FGTPen& Pen, float Time, float Ground = 1.f);
	/** Fills a 16:9 picture. */
	void DrawCast(FGTPen& Pen, const FGTCast& Cast);
	/** Any of them by name with stand-in voices, for checking frames: boot memory notice breach subtitle title ident vigil address1 address2 address3 standby incident. */
	bool DrawNamed(FGTPen& Pen, const FString& Name, float Time);
	inline bool IsCast(const FString& Name) { return Name == TEXT("ident") || Name == TEXT("vigil") || Name == TEXT("standby") || Name == TEXT("incident") || Name.Left(7) == TEXT("address"); }
}
