// SPDX-License-Identifier: GPL-3.0+
#pragma once

#include <switch.h>

namespace SwitchInput
{
	struct PadSample
	{
		u64 buttons;
		HidAnalogStickState left;
		HidAnalogStickState right;
		bool single;
	};

	// Normalize raw Npad input into the same logical layout used by a full controller.
	// The rail buttons face up, and the analog stick is on the left in both layouts.
	constexpr PadSample NormalizePad(u32 style, u64 raw, HidAnalogStickState left, HidAnalogStickState right)
	{
		// Player 1 can aggregate handheld and external inputs. Never rotate full controllers.
		if (style & HidNpadStyleSet_NpadFullCtrl)
			return {raw, left, right, false};
		const bool is_left = (style & HidNpadStyleTag_NpadJoyLeft) != 0;
		const bool is_right = (style & HidNpadStyleTag_NpadJoyRight) != 0;
		if (is_left == is_right)
			return {raw, left, right, false};

		u64 buttons = 0;
		const auto map = [&](u64 from, u64 to) {
			if (raw & from)
				buttons |= to;
		};
		if (is_left)
		{
			map(HidNpadButton_Down, HidNpadButton_A);
			map(HidNpadButton_Left, HidNpadButton_B);
			map(HidNpadButton_Right, HidNpadButton_X);
			map(HidNpadButton_Up, HidNpadButton_Y);
			map(HidNpadButton_LeftSL, HidNpadButton_L);
			map(HidNpadButton_LeftSR, HidNpadButton_R);
			map(HidNpadButton_L, HidNpadButton_ZL);
			map(HidNpadButton_ZL, HidNpadButton_ZR);
			map(HidNpadButton_StickL, HidNpadButton_StickL);
			map(HidNpadButton_Minus, HidNpadButton_Plus);
			return {buttons, {-left.y, left.x}, {}, true};
		}
		map(HidNpadButton_X, HidNpadButton_A);
		map(HidNpadButton_A, HidNpadButton_B);
		map(HidNpadButton_Y, HidNpadButton_X);
		map(HidNpadButton_B, HidNpadButton_Y);
		map(HidNpadButton_RightSL, HidNpadButton_L);
		map(HidNpadButton_RightSR, HidNpadButton_R);
		map(HidNpadButton_R, HidNpadButton_ZL);
		map(HidNpadButton_ZR, HidNpadButton_ZR);
		map(HidNpadButton_StickR, HidNpadButton_StickL);
		map(HidNpadButton_Plus, HidNpadButton_Plus);
		return {buttons, {right.y, -right.x}, {}, true};
	}

	// The quick menu expects digital directions. Do not send these synthetic buttons to the game.
	constexpr u64 MenuButtons(const PadSample& pad)
	{
		u64 held = pad.buttons;
		if (pad.single)
		{
			constexpr s32 threshold = 16000;
			if (pad.left.x < -threshold) held |= HidNpadButton_Left;
			if (pad.left.x > threshold) held |= HidNpadButton_Right;
			if (pad.left.y < -threshold) held |= HidNpadButton_Down;
			if (pad.left.y > threshold) held |= HidNpadButton_Up;
		}
		return held;
	}
}
