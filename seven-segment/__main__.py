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

    # Check that the input follows MM:SS format
    if not fullmatch(r"\d{2}:[0-5]\d", value):
        raise ArgumentTypeError(
            "Timer must be in MM:SS format (example: 05:30)"
        )

    # Separate minutes and seconds
    minutes, seconds = map(int, value.split(":"))

    # Convert minutes and seconds into total seconds
    total_seconds = minutes * 60 + seconds

    # Make sure the timer is greater than zero
    if total_seconds == 0:
        raise ArgumentTypeError(
            "Timer must be greater than 00:00"
        )

    # Return the validated time
    return total_seconds

def main():
    clock = None
    channels_set = False
    clock_pattern = compile(r"([12]?)(\d):([0-5])(\d)")

    try:
        parser = ArgumentParser(description='Seven-Segment Clock Display')
        parser.add_argument('mode',
                            default='clock',
                            const='clock',
                            nargs='?',
                            choices=['clock', 'timer', 'stopwatch', 'freeform'],
                            help='list of modes (default: %(default)s)')
        parser.add_argument('-a',
                            '--alarm',
                            action='store',
                            help="Alarm time, H:MM format (24hr)")
        parser.add_argument('-m',
                            '--music',
                            action='store',
                            help="Music to play as alarm")
        parser.add_argument('-t',
                    '--timerstart',
                    type=parse_timer_start,
                    help="Timer start, MM:SS format")

        args = parser.parse_args()

        # Setup and Initialize the GPIO pins
        init_display(channels_set)

        if args.mode == 'clock':
            alarm = None
            music_file = None
            if args.alarm is not None:
                m = clock_pattern.match(args.alarm)
                if m is None:
                    print(f"ERROR: Invalid alarm argument '{args.alarm}'. Must be 'H:MM'")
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
            # Stay in 'clock' mode until Ctrl+c
            while True:
                sleep(1.0)

        elif args.mode == 'stopwatch':
            # ADD YOUR CODE HERE (then remove 'pass')
            pass

        elif args.mode == 'timer':
            # ADD YOUR CODE HERE (then remove 'pass')
            
        elif args.mode == 'timer':

            # Make sure the user provided a starting time
            if args.timerstart is None:
                parser.error("Timer mode requires -t or --timerstart")

            print("Running 'timer' mode ...")

            # Make sure the LED starts turned off
            set_led(False)

            # Store the starting time in seconds
            start_seconds = args.timerstart

            # Calculate the exact time the countdown should finish
            end_time = monotonic() + start_seconds

            # Initialize colon blinking
            colon = True
            last_blink = monotonic()

            # Initialize LED blinking
            led = False
            last_led_blink = monotonic()

            # Track whether the timer has finished
            timer_finished = False

            # Track whether the button has been released
            button_released = False

            # Continuously update the timer
            while True:

                # Get the current time
                current_time = monotonic()

                # Check whether the timer is still running
                if not timer_finished:

                    # Calculate how many seconds remain
                    remaining = max(
                        0, int(end_time - current_time + 0.999)
                    )

                    # Convert remaining seconds into minutes and seconds
                    minutes = remaining // 60
                    seconds = remaining % 60

                    # Convert the time into four display digits
                    digits = f"{minutes:02d}{seconds:02d}"

                    # Blink the colon every half second
                    if current_time - last_blink >= 0.5:
                        colon = not colon
                        last_blink = current_time

                    # Check whether the timer has reached zero
                    if remaining == 0:
                        timer_finished = True

                        # Keep the colon illuminated
                        colon = True

                        # Check whether the button is already released
                        button_released = not get_button_pressed()

                        print("Timer finished!")

                else:

                    # Keep displaying 00:00
                    digits = "0000"
                    colon = True

                    # Blink the LED every half second
                    if current_time - last_led_blink >= 0.5:

                        # Switch the LED between on and off
                        led = not led

                        # Update the physical LED
                        set_led(led)

                        # Record when the LED last changed
                        last_led_blink = current_time

                    # Check whether the button has been released
                    if not get_button_pressed():
                        button_released = True

                    # Stop the timer when the button is pressed again
                    elif button_released:

                        # Turn off the LED
                        set_led(False)

                        print("Timer stopped")

                        # Exit the timer loop
                        break

                # Refresh the seven-segment display
                activate_displays(digits, set_colon=colon)


        else:   # args.mode == 'freeform'

            # Let user enter 4 characters
            string = input("Enter what you want the clock display to print: ")

            # Parse Clock entry
            m = clock_pattern.match(string)
            if m is None:
                pass
            elif m.group(1) == '2' and m.group(2) not in "0123":
                raise ValueError("Clock - Invalid entry")
            else:
                print("Valid clock entry")
                # Sets the Digits
                if m.group(1) == '':
                    digits = " "
                else:
                    digits = m.group(1)
                for i in range(2, 5):
                    digits += m.group(i)
                while True:
                    activate_displays(digits, set_colon=True)
            print("not a clock entry")

            # Parse number
            try:
                # noinspection PyUnusedLocal
                value = float(string)
                print("Valid number")
                # TODO: write your code here!
                # Watch for negative values, floating points...
            except ValueError:
                pass
                print("not a number")

            # Parse anything else
            valid_char = ''.join(list(SEGS_FOR_CHAR.keys())).replace("-", "\\-").replace("[","\[").replace("]","\]")
            print(valid_char)
            pattern = compile(
                rf"([{valid_char}])?(\.)?([{valid_char}])?(\.)?(:)?([{valid_char}])?(\.)?(')?([{valid_char}])?(\.)?")
            m = pattern.match(string)
            if m is None:
                pass
            elif m.groups() != (None, None, None, None, None, None, None, None, None, None):
                digit_group_indexes = [1, 3, 6, 9]
                dp_group_indexes = [2, 4, 7, 10]
                print(m.groups())
                digits = ""
                dp = [False] * 4
                for i in digit_group_indexes:
                    if m.group(i) is None:
                        digits += " "
                    else:
                        digits += m.group(i)
                dp_idx = 0
                for i in dp_group_indexes:
                    dp[dp_idx] = m.group(i) is not None
                    dp_idx += 1
                set_colon = m.group(5) is not None
                set_thousand = m.group(8) is not None
                while True:
                    activate_displays(digits, decimal_point=dp, set_colon=set_colon, set_thousand=set_thousand)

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
