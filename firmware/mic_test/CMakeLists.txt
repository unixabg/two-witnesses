# SPDX-FileCopyrightText: 2026 Richard Nelson
# SPDX-License-Identifier: Apache-2.0
# mic_test - a bench check for an I2S microphone (ICS-43434, INMP441) on one board, apart from
# the mesh: it prints the sound level once a second on both serial ports. See README.md.
cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(mic_test)
