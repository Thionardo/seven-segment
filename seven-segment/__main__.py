
#!/usr/bin/python

# seven-segment module Main function
# Author: Eddy Ferre - ferree@seattleu.edu

from traceback import print_exc
from sys import stdout
from os import path
from re import compile, fullmatch
from argparse import ArgumentParser, ArgumentTypeError
from time import monotonic

from .display import *
from .clock import Clock


def parse_timer_start(value):
    if not fullmatch(r"\d{2}:[0-5]\d", value):
        raise ArgumentTypeError(
            "Timer must be in MM:SS format (example: 05:30)"
        )

    minutes, seconds = map(int, value.split(":"))
    total_seconds = minutes * 60 + seconds

    if total_seconds == 0:
        raise ArgumentTypeError("Timer must be greater than 00:00")

    return total_seconds


def main():
    clock = None
    channels_set = False
    clock_pattern = compile(r"([12]?)(\d):([0-5])(\d)")

    try:
        parser = ArgumentParser(description='Seven-Segment Clock Display')

        parser.add_argument(
            'mode',
            default='clock',
            const='clock',
            nargs='?',
            choices=['clock', 'timer', 'stopwatch', 'freeform'],
            help='list of modes (default: %(default)s)'
        )

        parser.add_argument(
            '-a',
            '--alarm',
            action='store',
            help="Alarm time, H:MM format (24hr)"
        )

        parser.add_argument(
            '-m',
            '--music',
            action='store',
            help="Music to play as alarm"
        )

        parser.add_argument(
            '-t',
            '--timerstart',
            type=parse_timer_start,
            help="Timer start, MM:SS format"
        )

        args = parser.parse_args()

        # Initialize GPIO pins
        init_display(channels_set)

        # ==========================================
        # CLOCK MODE
        # ==========================================

        if args.mode == 'clock':

            alarm = None
            music_file = None

            if args.alarm is not None:
                m = clock_pattern.match(args.alarm)

                if m is None:
                    print(
                        f"ERROR: Invalid alarm argument "
                        f"'{args.alarm}'. Must be 'H:MM'"
                    )
                else:
                    print(f"Alarm set to {args.alarm}")

                    alarm = args.alarm.replace(":", "")

                    if m.group(1) == '':
                        alarm = " " + alarm

                    if args.music is not None:
                        if path.isfile(args.music):
                            music_file = args.music
                        else:
                            print(f"ERROR: Cannot find '{args.music}' file")

            print("Running 'clock' mode ...")

            clock = Clock()
            clock.set_alarm(alarm)
            clock.set_music(music_file)
            clock.start()

            while True:
                sleep(1.0)

        # ==========================================
        # STOPWATCH MODE
        # ==========================================

        elif args.mode == 'stopwatch':

            print("Running 'stopwatch' mode ...")

            # States:
            # 0 = Ready
            # 1 = Running
            # 2 = Stopped

            state = 0

            start_time = 0.0
            elapsed_time = 0.0

            # Initialize LED
            set_led(False)

            led = False
            last_led_blink = monotonic()

            # Remember whether the button has been pressed.
            # An action happens when that press is released.
            button_was_pressed = get_button_pressed()

            while True:

                current_time = monotonic()

                button_pressed = get_button_pressed()
                button_event = False

                # Detect a complete button press and release
                if button_pressed:
                    button_was_pressed = True

                elif button_was_pressed:
                    button_was_pressed = False
                    button_event = True

                # ----------------------------------
                # STATE A: READY
                # Display 000.0, LED off
                # ----------------------------------

                if state == 0:

                    elapsed_time = 0.0
                    set_led(False)

                    if button_event:
                        state = 1
                        start_time = current_time
                        elapsed_time = 0.0

                        led = False
                        set_led(False)
                        last_led_blink = current_time

                # ----------------------------------
                # STATE B: RUNNING
                # Count up, LED blinking
                # ----------------------------------

                elif state == 1:

                    if button_event:

                        # Save elapsed time and freeze stopwatch
                        elapsed_time = current_time - start_time

                        state = 2

                        # LED stays on when stopped
                        led = True
                        set_led(True)

                    else:

                        elapsed_time = current_time - start_time

                        # Blink LED every half second
                        if current_time - last_led_blink >= 0.5:

                            led = not led
                            set_led(led)

                            last_led_blink = current_time

                # ----------------------------------
                # STATE C: STOPPED
                # Frozen time, LED on
                # ----------------------------------

                elif state == 2:

                    if button_event:

                        # Reset to ready state
                        state = 0

                        elapsed_time = 0.0

                        led = False
                        set_led(False)

                # ----------------------------------
                # UPDATE DISPLAY
                # ----------------------------------

                if state == 0:
                    tenths = 0

                else:
                    tenths = min(9999, int(elapsed_time * 10))

                # Format as XXX.X
                digits = f"{tenths // 10:03d}{tenths % 10}"

                # Decimal point between third and fourth digits
                decimal = [False, False, True, False]

                activate_displays(
                    digits,
                    decimal_point=decimal
                )

        # ==========================================
        # TIMER MODE
        # ==========================================

        elif args.mode == 'timer':

            if args.timerstart is None:
                parser.error("Timer mode requires -t or --timerstart")

            print("Running 'timer' mode ...")

            start_seconds = args.timerstart
            end_time = monotonic() + start_seconds

            timer_finished = False
            colon = True

            led = False
            last_blink = monotonic()
            last_led_blink = monotonic()

            button_released = False

            while True:

                current_time = monotonic()

                if not timer_finished:

                    remaining = max(
                        0,
                        int(end_time - current_time + 0.999)
                    )

                    minutes = remaining // 60
                    seconds = remaining % 60

                    digits = f"{minutes:02d}{seconds:02d}"

                    if current_time - last_blink >= 0.5:
                        colon = not colon
                        last_blink = current_time

                    if remaining == 0:

                        timer_finished = True
                        digits = "0000"
                        colon = True

                        last_led_blink = current_time

                        button_released = not get_button_pressed()

                        print("Timer finished!")

                else:

                    digits = "0000"
                    colon = True

                    # Blink LED every half second
                    if current_time - last_led_blink >= 0.5:

                        led = not led
                        set_led(led)

                        last_led_blink = current_time

                    # Wait for button release, then press
                    if not get_button_pressed():

                        button_released = True

                    elif button_released:

                        set_led(False)

                        print("Timer stopped")
                        break

                activate_displays(
                    digits,
                    set_colon=colon
                )

        # ==========================================
        # FREEFORM MODE
        # ==========================================

        else:

            string = input(
                "Enter what you want the clock display to print: "
            )

            # Check for clock format
            m = clock_pattern.match(string)

            if m is not None:

                if m.group(1) == '2' and m.group(2) not in "0123":
                    raise ValueError("Clock - Invalid entry")

                print("Valid clock entry")

                if m.group(1) == '':
                    digits = " "
                else:
                    digits = m.group(1)

                for i in range(2, 5):
                    digits += m.group(i)

                while True:
                    activate_displays(
                        digits,
                        set_colon=True
                    )

            # Check for number
            try:

                value = float(string)

                print("Valid number")
                print("Number display is not implemented yet.")

            except ValueError:
                pass

            # Check for other display characters
            valid_char = (
                ''.join(list(SEGS_FOR_CHAR.keys()))
                .replace("-", r"\-")
                .replace("[", r"\[")
                .replace("]", r"\]")
            )

            pattern = compile(
                rf"([{valid_char}])?(\.)?"
                rf"([{valid_char}])?(\.)?(:)?"
                rf"([{valid_char}])?(\.)?(')?"
                rf"([{valid_char}])?(\.)?"
            )

            m = pattern.match(string)

            if m is not None and m.groups() != (
                None, None, None, None, None,
                None, None, None, None, None
            ):

                digit_group_indexes = [1, 3, 6, 9]
                dp_group_indexes = [2, 4, 7, 10]

                digits = ""
                dp = [False] * 4

                for i in digit_group_indexes:

                    if m.group(i) is None:
                        digits += " "
                    else:
                        digits += m.group(i)

                for dp_idx, i in enumerate(dp_group_indexes):
                    dp[dp_idx] = m.group(i) is not None

                set_colon = m.group(5) is not None
                set_thousand = m.group(8) is not None

                while True:
                    activate_displays(
                        digits,
                        decimal_point=dp,
                        set_colon=set_colon,
                        set_thousand=set_thousand
                    )

            digits = "-Err"

            print(f"Could not parse entry, showing: '{digits}'")

            while True:
                activate_displays(digits)

    except KeyboardInterrupt:

        if clock is not None:
            clock.stop()

        print("\b\b  \nCtrl+c pressed, exiting")

    except ValueError as e:
        print(e)

    except Exception:

        print("-" * 60)
        print_exc(file=stdout)
        print("-" * 60)

    finally:
        cleanup()


if __name__ == "__main__":
    main()
