# mic_test: is the microphone wired and alive?

A bench check for an I2S microphone (ICS-43434, INMP441) on one board, apart from the mesh.
It prints the sound level once a second, on the native USB port and on the UART/COM port.
No sound is kept or sent: only the numbers.

Wiring: BCLK/SCK GPIO 4, LRCL/WS GPIO 5, DOUT/SD GPIO 6, 3V/VDD 3V3, GND GND, SEL/LR GND.

## Flash it (the board keeps its number, group and settings)

Only the program slot and the slot record are written; the settings (nvs) are not touched.
With the board on the cable (here `/dev/ttyACM1`; `ls /dev/ttyACM*` before and after
plugging it in), in download mode (hold BOOT, tap RST, let go of BOOT):

    ~/scratch-esp/bin/python -m esptool --chip esp32s3 --port /dev/ttyACM1 \
        write-flash 0x11000 ota_data_initial.bin 0x20000 mic_test.bin

Tap RST. Then watch it (Ctrl-] to quit):

    ~/scratch-esp/bin/python -m serial.tools.miniterm /dev/ttyACM1 115200

    mic  L  rms  -62.0 dBFS (~ 58 dB SPL)  peak  -48.3 dBFS  |#######        |   R  silent

- one slot lively, the other `silent`: good (L with SEL/LR to GND, R with it to 3V3)
- clap or talk: the bar and the numbers jump; a quiet room sits low and steady
- both `silent`: no data on GPIO 6: the data wire, power, or a solder joint
- `all ones`: the data pin is held high: a short to 3V3?
- the dB SPL is rough (dBFS + 120, from the data sheet's sensitivity)

## Back to tw_node

    PORT=/dev/ttyACM1 ~/tw-kit/flash_board.sh

and choose `[p]` (all but its settings); keep its group, number and settings when it asks.
It rejoins the mesh as before.

## Build it

    . ~/esp-idf/export.sh && cd firmware/mic_test && idf.py build
    (build/mic_test.bin, build/ota_data_initial.bin)
