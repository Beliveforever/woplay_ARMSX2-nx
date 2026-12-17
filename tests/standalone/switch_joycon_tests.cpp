// SPDX-License-Identifier: GPL-3.0+
// Compile with the Switch or Switch 2 SDK and -std=c++20 -fsyntax-only.

#include "../../switch/SingleJoyCon.h"

namespace
{
	using namespace SwitchInput;
	constexpr u64 menu = HidNpadButton_L | HidNpadButton_R | HidNpadButton_Plus;
	constexpr u64 left_menu = HidNpadButton_LeftSL | HidNpadButton_LeftSR | HidNpadButton_Minus;
	constexpr u64 right_menu = HidNpadButton_RightSL | HidNpadButton_RightSR | HidNpadButton_Plus;
	constexpr auto left = NormalizePad(HidNpadStyleTag_NpadJoyLeft, left_menu, {20000, 0}, {});
	constexpr auto right = NormalizePad(HidNpadStyleTag_NpadJoyRight, right_menu, {}, {0, 21000});

	// Moving the stick while opening the menu must leave the physical release mask unchanged.
	static_assert(left.buttons == menu && MenuDirections(left) == HidNpadButton_Up);
	static_assert(right.buttons == menu && MenuDirections(right) == HidNpadButton_Right);
	static_assert(left.left.y == 20000 && right.left.x == 21000 && right.right.y == 0);
	static_assert(NormalizePad(HidNpadStyleTag_NpadJoyLeft, HidNpadButton_Down, {}, {}).buttons == HidNpadButton_A);
	static_assert(NormalizePad(HidNpadStyleTag_NpadJoyRight, HidNpadButton_StickR, {}, {}).buttons == HidNpadButton_StickL);

	constexpr auto handheld = NormalizePad(HidNpadStyleTag_NpadHandheld, HidNpadButton_A, {}, {123, 456});
	constexpr auto mixed = MergeHandheld(right, handheld);
	static_assert(mixed.buttons == (menu | HidNpadButton_A));
	static_assert(mixed.left.x == 21000 && mixed.right.x == 123 && mixed.right.y == 456);
	static_assert(MergeHandheld(left, {{}, {321, 0}, {}, false}).left.x == 321);

	constexpr auto paired = NormalizePad(HidNpadStyleTag_NpadJoyDual, HidNpadButton_StickR, {0, 20000}, {});
	static_assert(paired.buttons == HidNpadButton_StickR && paired.left.y == 20000 && !MenuDirections(paired));
}
