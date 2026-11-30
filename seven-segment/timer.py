 # Make sure the user provided a starting ti # Make sure the user provided a starting time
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

