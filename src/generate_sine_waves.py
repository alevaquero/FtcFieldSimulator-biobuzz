#!/usr/bin/env python3
"""
UDP Sine Wave Generator for FTC Field Simulator Time Series Plotter.

Generates multiple simultaneous sinusoidal signals with configurable phase shifts,
added random noise, and streams them via UDP at a rate of 30 Hz.
"""

import socket
import time
import math
import random
import argparse

# --- Defaults ---
DEFAULT_IP = "127.0.0.1"
DEFAULT_PORT = 7778
DEFAULT_LOOPS_PER_SEC = 30
DEFAULT_NUM_SIGNALS = 3
DEFAULT_FREQUENCY_HZ = 0.5
DEFAULT_AMPLITUDE = 10.0
DEFAULT_NOISE_LEVEL = 1.0


def get_current_timestamp_ms() -> int:
    """Returns absolute epoch timestamp in milliseconds."""
    return int(time.time() * 1000)


def send_udp_message(sock: socket.socket, ip: str, port: int, message: str) -> None:
    """Encodes and sends a string payload over UDP."""
    sock.sendto(message.encode("utf-8"), (ip, port))


def setup_plot_environment(
    sock: socket.socket,
    ip: str,
    port: int,
    num_signals: int,
    amplitude: float,
    noise_level: float,
) -> None:
    """Configures axis units, limits, and series names on the plotter."""
    now = get_current_timestamp_ms()

    # Set Y-axis title and limits
    y_margin = (amplitude + noise_level) * 1.25
    send_udp_message(sock, ip, port, f'YUNITS {now} "Amplitude"')
    time.sleep(0.005)
    send_udp_message(
        sock, ip, port, f"YLIMITS {now + 1} {-y_margin:.2f} {y_margin:.2f}"
    )
    time.sleep(0.005)

    # Name each series with its phase angle
    for i in range(num_signals):
        phase_deg = (360.0 * i) / num_signals
        style_id = i + 1  # 1-indexed style / series ID
        series_label = f"Phase {phase_deg:.0f}°"
        send_udp_message(
            sock, ip, port, f'SERIESNAMELINE {now + 2 + i} "{series_label}" {style_id}'
        )
        time.sleep(0.005)


def run_generator(
    ip: str,
    port: int,
    loops_per_sec: float,
    num_signals: int,
    frequency_hz: float,
    amplitude: float,
    noise_level: float,
    duration_sec: float = None,
) -> None:
    """Runs the main loop generating sinusoidal signals with added noise at 30 Hz."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    interval_sec = 1.0 / loops_per_sec
    phases = [(2.0 * math.pi * i) / num_signals for i in range(num_signals)]

    print("=" * 60)
    print("  FTC Field Simulator - Time Series Plotter Generator")
    print("=" * 60)
    print(f"Target:        {ip}:{port}")
    print(f"Rate:          {loops_per_sec} loops/sec (interval ~{interval_sec*1000:.1f} ms)")
    print(f"Signals:       {num_signals} sin waves")
    print(f"Frequency:     {frequency_hz} Hz")
    print(f"Amplitude:     {amplitude} (Limits: ±{(amplitude + noise_level)*1.25:.1f})")
    print(f"Noise Level:   ±{noise_level}")
    for i in range(num_signals):
        print(f"  Signal {i+1} (Style {i+1}): PhaseOffset = {(360.0 * i)/num_signals:.1f}°")
    print("=" * 60)
    print("Press Ctrl+C to stop.\n")

    # Send setup configuration messages
    setup_plot_environment(sock, ip, port, num_signals, amplitude, noise_level)

    start_time = time.perf_counter()
    loop_count = 0

    try:
        while True:
            current_time = time.perf_counter()
            elapsed_time = current_time - start_time

            if duration_sec and elapsed_time >= duration_sec:
                print(f"Completed requested duration of {duration_sec}s.")
                break

            ts_ms = get_current_timestamp_ms()

            # Calculate and send each sinusoidal signal with its phase shift
            for i in range(num_signals):
                phase = phases[i]
                clean_value = amplitude * math.sin(2.0 * math.pi * frequency_hz * elapsed_time + phase)
                noise = random.uniform(-noise_level, noise_level)
                signal_val = clean_value + noise

                style_id = i + 1
                msg = f"LINE {ts_ms} {style_id} {signal_val:.4f}"
                send_udp_message(sock, ip, port, msg)

            loop_count += 1

            # Precise timing control for 30 Hz loop
            next_target_time = start_time + loop_count * interval_sec
            time_to_sleep = next_target_time - time.perf_counter()
            if time_to_sleep > 0:
                time.sleep(time_to_sleep)

    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        sock.close()
        print("UDP Socket closed. Done.")


def main():
    parser = argparse.ArgumentParser(
        description="Generate multiple phase-shifted sinusoidal UDP signals for FTC Field Simulator Plotter."
    )
    parser.add_argument("--ip", type=str, default=DEFAULT_IP, help="Simulator IP address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Plotter UDP port (default: 7778)")
    parser.add_argument("--hz", type=float, default=DEFAULT_LOOPS_PER_SEC, help="Loops per second / sampling rate (default: 30)")
    parser.add_argument("--signals", type=int, default=DEFAULT_NUM_SIGNALS, help="Number of simultaneous signals (default: 3)")
    parser.add_argument("--freq", type=float, default=DEFAULT_FREQUENCY_HZ, help="Sinusoid frequency in Hz (default: 0.5)")
    parser.add_argument("--amp", type=float, default=DEFAULT_AMPLITUDE, help="Sinusoid amplitude (default: 10.0)")
    parser.add_argument("--noise", type=float, default=DEFAULT_NOISE_LEVEL, help="Noise level / amplitude (default: 1.0)")
    parser.add_argument("--duration", type=float, default=None, help="Optional duration in seconds (default: run indefinitely)")

    args = parser.parse_args()

    run_generator(
        ip=args.ip,
        port=args.port,
        loops_per_sec=args.hz,
        num_signals=args.signals,
        frequency_hz=args.freq,
        amplitude=args.amp,
        noise_level=args.noise,
        duration_sec=args.duration,
    )


if __name__ == "__main__":
    main()
