@echo off
set PROGRAMMER="C:\ST\STM32CubeIDE_1.19.0\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.win32_2.2.200.202503041107\tools\bin\STM32_Programmer_CLI.exe"
if not exist %PROGRAMMER% (
    set PROGRAMMER="C:\Program Files\STMicroelectronics\STM32Cube\STM32CubeProgrammer\bin\STM32_Programmer_CLI.exe"
)
echo ========================================================
echo Flashing InsituMicron Creep Firmware (I2C Recovery Fix)
echo ========================================================
%PROGRAMMER% -c port=SWD -w "%~dp0Creep_lc_ds.bin" 0x08000000 -v -rst
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Flashing failed. Please make sure the STM32 Nucleo USB cable is connected!
) else (
    echo.
    echo [SUCCESS] Firmware flashed and verified successfully!
)
pause

