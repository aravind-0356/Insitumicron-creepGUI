# docs/handover/build_creep_master_handover.py
"""
Generator script for InsituMicron Creep Master Technical Handover Manual.
Consolidates all 11 technical handover areas into a single master document.
Produces: docs/handover/InsituMicron_Creep_Master_Technical_Handover_Manual_V1.0.docx
"""
import os
import sys
import openpyxl

# Add script directory to sys.path
sys.path.insert(0, os.path.dirname(__file__))

from builder_common import (
    create_base_document, add_title_page, setup_header_footer,
    add_document_control, add_table_of_contents, add_chapter_heading,
    add_section_heading, add_sub_heading, add_callout, add_code_block,
    add_def_table, add_header_table
)
from docx.shared import Inches, Pt, RGBColor


def load_electrical_bom(bom_path):
    """Load electrical BOM rows from Creep Test IIT BHU BOM Electricals.xlsx."""
    rows = []
    if not os.path.exists(bom_path):
        return rows
    try:
        wb = openpyxl.load_workbook(bom_path, data_only=True)
        ws = wb.active
        raw_rows = list(ws.iter_rows(values_only=True))
        # Skip header row (row index 0)
        for r in raw_rows[1:]:
            item_no = str(r[0]).strip() if r[0] is not None else ""
            if not item_no or item_no == "None":
                continue
            # Format item number nicely (e.g. 5.0 -> 6 or 5)
            try:
                item_no_str = str(int(float(item_no)))
            except ValueError:
                item_no_str = item_no

            part_name = str(r[1]).strip() if r[1] is not None else "-"
            purpose = str(r[2]).strip() if r[2] is not None else "-"
            mfg = str(r[3]).strip() if r[3] is not None else "Generic"
            qty = str(r[5]).strip() if r[5] is not None else "1"
            try:
                qty_str = str(int(float(qty)))
            except ValueError:
                qty_str = qty
            supplier = str(r[8]).strip() if len(r) > 8 and r[8] is not None else "-"

            # Clean up newlines in text
            part_name = part_name.replace("\n", " ").strip()
            purpose = purpose.replace("\n", " ").strip()

            rows.append([item_no_str, part_name, purpose, mfg, qty_str, supplier])
    except Exception as e:
        print(f"Warning: Failed to load BOM Excel: {e}")
    return rows


def build_creep_master_manual(output_docx_path, bom_path):
    print(f"Building InsituMicron Creep Master Handover Manual: {output_docx_path}...")
    doc = create_base_document()

    logo_path = os.path.abspath("InsituMicronlogo.jpg")

    # =========================================================================
    # TITLE PAGE
    # =========================================================================
    add_title_page(
        doc,
        main_title="Master Technical Handover Manual: Creep Testing System",
        subtitle="Comprehensive Engineering Guide for Embedded Firmware, Software Architecture, and Electrical Hardware (IIT BHU Deployment)",
        system_model="InsituMicron Electromechanical Creep Testing Rig (IIT BHU)",
        doc_version="Software v1.1.0 / Firmware v1.0",
        doc_date="2026-10-23",
        author="Aravind, Embedded Systems Engineer (InsituMicron)",
        reviewer="Engineering Team / Custodian",
    )

    # =========================================================================
    # RUNNING HEADERS AND FOOTERS
    # =========================================================================
    setup_header_footer(
        doc,
        short_title="InsituMicron Creep Handover Manual | IIT BHU Deployment",
        doc_version="v1.1.0",
        doc_date="2026-10-23",
        logo_path=logo_path if os.path.exists(logo_path) else None,
    )

    # =========================================================================
    # DOCUMENT CONTROL BLOCK
    # =========================================================================
    history = [
        ["1.0", "2026-10-23", "Aravind (Embedded)", "Engineering Team", "Initial release of comprehensive master technical handover manual for IIT BHU creep system."],
    ]
    add_document_control(doc, history)

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    add_table_of_contents(doc)

    # =========================================================================
    # CHAPTER 1: HANDOVER INDEX AND SYSTEM INVENTORY
    # =========================================================================
    add_chapter_heading(doc, 1, "Handover Index and System Inventory")

    add_callout(
        doc, "DANGER", "FUNCTIONAL SAFETY AND HIGH FORCE HAZARDS",
        "The InsituMicron Creep Testing System operates under constant tensile dead-weight and servo loading with a "
        "structural rating of +/- 5000 N (+/- 5 kN). A motor runaway or firmware stall during specimen hold poses an immediate "
        "crush or projectile hazard upon specimen rupture. Read Chapter 2 (Architecture), Chapter 4 (Firmware), and "
        "Chapter 7 (Safety Risk Register) before energizing the 24V servo drive."
    )

    add_callout(
        doc, "NOTE", "DOCUMENT PURPOSE AND GOVERNING AUTHORITY",
        "This master document serves as the authoritative, self-contained technical handover for the InsituMicron Creep "
        "Testing System deployed at the Indian Institute of Technology (BHU), Varanasi. It equips an embedded systems, "
        "software, or instrumentation engineer to independently maintain, debug, re-flash, build, and safely modify "
        "the physical machine, firmware, and desktop control software without prior author briefings."
    )

    add_section_heading(doc, "1.1", "Author Identity and Handover Context")
    doc.add_paragraph(
        "[OWNER] Author: Aravind, Embedded Systems Engineer at InsituMicron. This document captures all architectural "
        "decisions, electrical schematics, firmware timing rules, software state machines, runbooks, and known hardware "
        "defects for the Creep testing machine. The companion repository GUI_Creep houses all software, firmware C sources, "
        "build specifications, and test validation suites."
    )

    add_section_heading(doc, "1.2", "Audience Reading Roadmap")
    doc.add_paragraph(
        "To maximize efficiency, different engineering disciplines should navigate this master manual in the following order:"
    )
    roadmap_defs = [
        ("Firmware Engineer", "Chapter 2 (Architecture) -> Chapter 4 (Firmware Guide) -> Chapter 7 (Safety & Known Issues) -> Chapter 8 (Decision Log) -> Chapter 10 (Quick Reference Card)."),
        ("Software / Qt Engineer", "Chapter 2 (Architecture) -> Chapter 5 (Software Guide) -> Chapter 6 (Runbooks) -> Chapter 7 (Known Issues) -> Chapter 9 (Roadmap)."),
        ("Electrical / Service Engineer", "Chapter 3 (Hardware & BOM) -> Chapter 6 (Operations & Runbooks) -> Chapter 7 (Safety Register) -> Chapter 10 (Quick Reference Card)."),
        ("Lab Manager / Custodian", "Chapter 1 (Inventory) -> Chapter 6 (Runbooks) -> Chapter 7 (Risk Register) -> Chapter 9 (Roadmap & Verification)."),
    ]
    add_def_table(doc, roadmap_defs)

    add_section_heading(doc, "1.3", "System Scope Boundaries")
    doc.add_paragraph(
        "[OWNER] The scope of this technical handover covers:"
    )
    doc.add_paragraph(
        "- In Scope: Insitumicron Creep GUI desktop application (PySide6, pyqtgraph), STM32F446RE embedded firmware (creep_firmware.c), "
        "Leadshine ELD2 servo driver Modbus communication, Micro-Epsilon LVDT sensor framing, I2C load cell non-blocking acquisition, "
        "AC mains power distribution and E-stop interlocks, post-test ASTM E139 creep analysis, PyInstaller and Inno Setup release toolchains.\n"
        "- Out of Scope: Optical camera vision system (the current deployment hardware at IIT BHU does not feature a camera), "
        "biaxial/tensile systems, kiosk enclosures, and standalone PCB physical gerber layouts."
    )

    add_section_heading(doc, "1.4", "Evidence Tagging Convention")
    doc.add_paragraph(
        "Every technical claim, parameter, and register definition in this document is explicitly tagged with its evidence source:"
    )
    tag_defs = [
        ("[CODE: file:function:line]", "Verified directly against production source code in the repository."),
        ("[CONFIG: file:key]", "Extracted directly from JSON machine configuration or Inno Setup script."),
        ("[DOC: document, section]", "Extracted from prior technical documentation or operating manuals."),
        ("[OWNER]", "Explicitly confirmed by the outgoing Embedded Systems Engineer (Aravind)."),
        ("[INFERRED]", "Reasoned from architectural patterns; verified through offline simulation tests."),
        ("[UNKNOWN]", "Information gap requiring subsequent field verification on physical hardware."),
    ]
    add_def_table(doc, tag_defs)

    add_section_heading(doc, "1.5", "Repository Module Manifest")
    doc.add_paragraph(
        "[CODE] The table below inventories every module in the GUI_Creep repository, detailing its functional responsibility, "
        "dependencies, and architectural role:"
    )
    repo_manifest = [
        ["main.py", "Application Entry", "DPI counter-scaling (0.6667 for 150% Windows scaling), global font, logging startup."],
        ["gui.py", "Composition Root", "MainWindow composition root, wires UI panels to controllers, manages closeEvent."],
        ["gui_panels.py", "Stateless UI Panels", "ConnectionPanel (USB serial), SamplePanel (geometry), plot style definitions."],
        ["gui_test_views.py", "Test Control Views", "UniaxialMotorControlPanel, SensorDisplayPanel, TestDashboardPanel, speed-to-RPM."],
        ["gui_analysis.py", "Analysis & Reporting UI", "AnalysisReportingPanel wrapping creep and tensile mathematical engines."],
        ["controllers.py", "Business Logic", "ErrorManager (3s debounce), PresetPositionController (10 presets), RecordingController."],
        ["data_worker.py", "Sensor Processing Worker", "Regex line parsing, 3-sample median filter, software tare, CSVWriter with fsync."],
        ["serial_handler.py", "Serial Transport Handler", "ST-Link USB-VCP auto-detection (VID 0x0483), background thread, auto-reconnect."],
        ["machine_config.py", "Hardware Safety Limits", "Loads config/machine_config.json: motor +/-1500 RPM, load 491 N, travel limits."],
        ["settings.py", "User Settings Persistence", "Manages settings.json in application directory for operator preferences."],
        ["power_management.py", "Windows Power Manager", "Win32 SetThreadExecutionState wrapper preventing PC sleep during creep tests."],
        ["logging_config.py", "Logging Infrastructure", "Rotating file handler (5MB x 5 backups), frozen vs dev path resolution."],
        ["test_recovery.py", "Crash Recovery Session", "Saves and loads current_test_session.json for post-crash test resumption."],
        ["creep_firmware.c", "STM32 Controller Firmware", "Production C firmware: USART1 Modbus, USART2 PC, USART3 LVDT, I2C2 load cell."],
        ["execution/creep_analysis.py", "Creep Analysis Math Engine", "Pure-math ASTM E139 rolling regression engine for secondary creep strain rate."],
        ["execution/material_analysis.py", "Tensile Analysis Math Engine", "Pure-math stress-strain analysis: Young's modulus, 0.2% yield, UTS."],
        ["execution/pdf_reporter.py", "PDF Report Generator", "ReportLab document generator creating formal engineering test reports."],
    ]
    add_header_table(doc, ["Module File", "Subsystem Role", "Functional Responsibility"], repo_manifest,
                     col_widths=[Inches(1.8), Inches(1.5), Inches(2.97)])

    # =========================================================================
    # CHAPTER 2: SYSTEM ARCHITECTURE AND DATA FLOW
    # =========================================================================
    add_chapter_heading(doc, 2, "System Architecture and Data Flow")

    add_callout(
        doc, "NOTE", "UNIFIED PHYSICAL TOPOLOGY",
        "[OWNER] The InsituMicron Creep Testing System is an integrated electromechanical machine designed for high-precision, "
        "long-duration creep and stress rupture testing under sustained tensile loads up to 5000 N. The system couples an "
        "ARM Cortex-M4 microcontroller directly with an industrial Leadshine DC servo drive, an S-type load cell conditioner, "
        "and an optical Micro-Epsilon LVDT displacement transducer."
    )

    add_section_heading(doc, "2.1", "Physical & Logical Topology Block Diagram")
    doc.add_paragraph(
        "[CODE: creep_firmware.c, BOM] The physical and communication topology of the Creep system is structured into three "
        "isolated electrical tiers:"
    )
    topo_steps = [
        ("Tier 1: Host PC Execution", "Industrial PC running Windows 10/11 x64 and the Insitumicron Creep GUI application. Connected to the STM32 microcontroller via a single USB-VCP cable (115200 baud, 8N1). Receives 20 Hz sensor telemetry and issues motion commands."),
        ("Tier 2: Embedded Controller", "STMicroelectronics STM32F446RE Nucleo board operating at 84 MHz. Executes deterministic sensor polling, Modbus RTU communication, E-stop monitoring, and stall detection."),
        ("Tier 3: Power & Actuation", "Schneider AC mains circuit breaker, contactor, and E-stop button feeding Mean Well 24V and 5V SMPS units. The 24V supply energizes the Leadshine ELD2 servo driver; the 5V supply powers the LVDT transducer and load cell conditioner."),
    ]
    add_def_table(doc, topo_steps)

    add_code_block(
        doc,
        "+---------------------------------------------------------------------------------+\n"
        "|                               HOST PC (Windows 10/11)                           |\n"
        "|  +--------------------+     +-------------------+     +----------------------+  |\n"
        "|  | InsituMicronGUI    | <-> | DataWorker / CSV  | <-> | SerialHandler        |  |\n"
        "|  | (PySide6 / Graphs) |     | (3-Med / fsync)   |     | (Auto-Reconnect)     |  |\n"
        "|  +--------------------+     +-------------------+     +----------------------+  |\n"
        "+------------------------------------------------------------------|--------------+\n"
        "                                                                   | USB-VCP (USART2)\n"
        "+------------------------------------------------------------------v--------------+\n"
        "|                       STM32F446RE EMBEDDED CONTROLLER (84 MHz)                  |\n"
        "|  +---------------------------------------------------------------------------+  |\n"
        "|  | Main Control Loop: 20 Hz Telemetry, Kill Switch (PB4), Stall Detector     |  |\n"
        "|  +---------------------------------------------------------------------------+  |\n"
        "|         | (USART1 DMA)                    | (USART3 IT)            | (I2C2 IT)  |\n"
        "|         | 115200 8N2                      | 256000 9-bit Even      | 100 kHz    |\n"
        "+---------|---------------------------------|------------------------|------------+\n"
        "          |                                 |                        |             \n"
        "          v                                 v                        v             \n"
        "+---------------------+           +--------------------+   +----------------------+\n"
        "| Leadshine ELD2      |           | Micro-Epsilon LVDT |   | S-Type Load Cell     |\n"
        "| DC Servo Driver     |           | induSENSOR DTD-10  |   | Signal Conditioner   |\n"
        "| (Modbus RTU Slave 1)|           | (Displacement mm)  |   | (I2C Addr 0x17)      |\n"
        "+---------------------+           +--------------------+   +----------------------+\n"
        "          ^                                 ^                        ^             \n"
        "          | 24V DC                          | 5V DC                  | 5V DC       \n"
        "+---------------------------------------------------------------------------------+\n"
        "| MAINS PROTECTION: 230V AC -> MCB (4A) -> Contactor (LC1E) -> E-Stop (XB5) -> SMPS|\n"
        "+---------------------------------------------------------------------------------+",
        caption="Creep System End-to-End Architectural and Signal Block Diagram"
    )

    add_section_heading(doc, "2.2", "End-to-End Sensor Acquisition Pipeline")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:635-666, data_worker.py:188-275] Force and displacement data are acquired, validated, and "
        "processed through a multi-stage deterministic pipeline spanning firmware and software:"
    )
    pipeline_steps = [
        ("1. Load Cell Sampling (10 Hz)", "STM32 firmware initiates non-blocking I2C2 write (0x01) to slave address 0x17. After a 30 ms conversion window, an I2C2 read fetches 4 bytes, unpacked as a little-endian float in kilograms (creep_firmware.c:425-455)."),
        ("2. LVDT Sampling (20 Hz)", "STM32 transmits a 6-byte binary poll frame over USART3 at 256000 baud. The 17-byte sensor response is verified by checksum; bytes [11..14] are extracted and adjusted by the design tare offset (-6.0 mm) to produce stroke in mm (creep_firmware.c:365-422)."),
        ("3. Telemetry Generation (20 Hz)", "Every 50 ms, the main loop scales kilograms to Newtons (kg * 9.81) and transmits ASCII line 'LOAD:<float>,DISP:<float>\\r\\n' over USART2 USB-VCP (creep_firmware.c:653-666)."),
        ("4. Reconnection Boot Rejection", "DataWorker checks reconnect age. If within 3.0 seconds of reconnection, uninitialized zero-packets (LOAD:0.000,DISP:0.0000) generated while the load conditioner boots are discarded (data_worker.py:223-236)."),
        ("5. Median Filtering (3-Sample)", "A sliding 3-sample median filter suppresses electrical noise spikes on the force channel (data_worker.py:240-244)."),
        ("6. Software Tare Subtraction", "Operator tare offsets (_load_offset and _disp_offset) are subtracted from the filtered values to yield active test readings."),
        ("7. UI Display Updates (~30 Hz)", "The ui_update signal emits updated readings to front-panel numeric readouts every 33 ms (data_worker.py:255-263)."),
        ("8. Graph Decimation (2 Hz)", "The plot_update signal updates pyqtgraph multi-channel plots at 500 ms intervals to minimize Qt paint overhead during multi-day creep tests (data_worker.py:265-274)."),
        ("9. Disk Logging with fsync", "The recording loop samples data at the configured rate (samples/hour) and flushes rows to CSV, executing os.fsync() on every write to guarantee physical disk persistence (data_worker.py:66, 314-328)."),
    ]
    add_def_table(doc, pipeline_steps)

    add_section_heading(doc, "2.3", "Motion Command Execution Pipeline")
    doc.add_paragraph(
        "[CODE: gui_test_views.py:451-470, creep_firmware.c:282-340] Motor actuation follows a strictly validated command path:"
    )
    motion_steps = [
        ("1. Operator Velocity Input", "The operator inputs linear crosshead speed in mm/sec into UniaxialMotorControlPanel."),
        ("2. Software Limit Verification", "The GUI validates speed against MCfg.max_crosshead_speed_mm_per_sec() (default 4.0 mm/sec). Over-limit values are rejected with a warning dialog."),
        ("3. Speed-to-RPM Conversion", "Linear speed is converted to rotational motor speed using the mechanical lead relation: RPM = int(round(mm_sec * 30.0))."),
        ("4. Serial Command Dispatch", "SerialHandler formats and transmits 'VEL:<rpm>\\n' followed by 'START\\n' over USB-Serial."),
        ("5. Firmware Validation & Clamping", "STM32 Process_Commands() parses the token and clamps RPM to +/- 1500 RPM. Commands are rejected if the PB4 kill switch is active."),
        ("6. Modbus RTU Frame Burst", "Leadshine_Send_Start() transmits five Modbus RTU frames over USART1 (Mode, Velocity, Accel, Decel, Start) with 5 ms inter-frame gaps."),
        ("7. Closed-Loop Stall Verification", "The 2.0s stall detection timer is armed. If the encoder moves fewer than 10 counts during motor run, an emergency stop is executed and 'ERR:STALL\\r\\n' is transmitted."),
    ]
    add_def_table(doc, motion_steps)

    add_section_heading(doc, "2.4", "Serial Message Protocol Specification")
    doc.add_paragraph(
        "[CODE: creep_firmware.c, data_worker.py:17-20] All host-to-controller communication occurs over USART2 at 115200 baud, "
        "8 data bits, no parity, 1 stop bit (8N1). Message framing uses CRLF ('\\r\\n') terminators:"
    )
    msg_spec = [
        ["LOAD:±xxx.xxx,DISP:±xxx.xxxx", "Controller -> Host", "20 Hz Telemetry", "Load in Newtons (kg * 9.81), Displacement in mm.", "LOAD:145.230,DISP:2.4512\\r\\n"],
        ["E:±xxxxxxx", "Controller -> Host", "20 Hz (Homing)", "Raw 32-bit Leadshine encoder position in pulses.", "E:-2655436\\r\\n"],
        ["KILL", "Controller -> Host", "Async Event", "Emergency stop triggered by PB4 low input.", "KILL\\r\\n"],
        ["ERR:STALL", "Controller -> Host", "Async Event", "Motor commanded to run but encoder moved < 10 pulses in 2s.", "ERR:STALL\\r\\n"],
        ["OVERLOAD:<msg>", "Controller -> Host", "Async Event", "Hardware sensor overload condition detected.", "OVERLOAD:TENSION\\r\\n"],
        ["START:<rpm>", "Host -> Controller", "Motion Command", "Atomic velocity set (-1500 to +1500 RPM) and motor start.", "START:120\\r\\n"],
        ["START", "Host -> Controller", "Motion Command", "Starts motor using current velocity and acceleration setpoints.", "START\\r\\n"],
        ["STOP", "Host -> Controller", "Motion Command", "Immediately halts motor drive via Modbus stop register (0x6002).", "STOP\\r\\n"],
        ["VEL:<rpm>", "Host -> Controller", "Parameter Set", "Pre-sets target motor velocity (-1500 to +1500 RPM).", "VEL:90\\r\\n"],
        ["VELSET:<rpm>", "Host -> Controller", "Dynamic Update", "Live velocity update while motor is running; skips mode resend.", "VELSET:150\\r\\n"],
        ["ACC:<val>", "Host -> Controller", "Parameter Set", "Sets acceleration rate (range 0 to 3000). Default: 50.", "ACC:100\\r\\n"],
        ["DEC:<val>", "Host -> Controller", "Parameter Set", "Sets deceleration rate (range 0 to 3000). Default: 50.", "DEC:100\\r\\n"],
    ]
    add_header_table(doc, ["Message Format", "Direction", "Category", "Description / Constraints", "Example Line"], msg_spec,
                     col_widths=[Inches(1.8), Inches(1.1), Inches(1.0), Inches(1.5), Inches(0.87)])

    add_section_heading(doc, "2.5", "Thread & Concurrency Architecture")
    doc.add_paragraph(
        "[CODE: gui.py, data_worker.py, serial_handler.py] To guarantee GUI responsiveness during tests running hundreds of hours, "
        "the software implements a multi-threaded architecture with strict synchronization rules:"
    )
    thread_defs = [
        ("Main GUI Thread (Qt)", "Owns InsituMicronGUI, UI widgets, pyqtgraph plots, and controller timers. Handles user interaction and executes slots. Must never execute blocking I/O."),
        ("Serial Read Thread (Python Thread)", "Daemon threading.Thread managed by SerialHandler. Blocks on serial.Serial.readline() with a 0.2s timeout. Emits data_received signal upon reading a valid line."),
        ("Recording Thread (Python Thread)", "Daemon threading.Thread managed by DataWorker. Samples sensor state at the user-configured rate (samples/hour) using time.sleep() pacing. Executes file I/O and os.fsync()."),
        ("Excel Export Worker (QThread)", "Dedicated QThread spawned at the end of recording. Converts raw CSV data into a formatted multi-tab Excel report without freezing the main application."),
    ]
    add_def_table(doc, thread_defs)

    add_section_heading(doc, "2.6", "Mechanical Conversions and Engineering Units")
    doc.add_paragraph(
        "[CODE: controllers.py:198-216, gui_test_views.py:437-449] The physical system relies on precise mechanical gearing "
        "and pitch equations. Any software modification must strictly preserve these ratios:"
    )
    unit_defs = [
        ("Encoder Pulses to Millimetres", "disp_mm = (pulses / 10000.0) * 2.0. Derived from 10,000 counts/rev encoder resolution and 2.0 mm mechanical ballscrew lead."),
        ("Encoder Pulses to Centimetres", "disp_cm = (pulses / 10000.0) * 0.2."),
        ("Linear Speed to Motor RPM", "RPM = int(round(speed_mm_sec * 30.0)). (Formula: speed_mm_sec * 60 s/min / 2.0 mm/rev = speed * 30)."),
        ("Load Cell Engineering Units", "Raw sensor conditioner outputs float in kilograms. Firmware converts kg to Newtons via: load_N = load_kg * 9.81f."),
        ("Sampling Rate Unit", "Configured in samples per HOUR (e.g. 20 samples/hr = 1 sample every 180 seconds). Interval formula: interval_s = 3600.0 / rate."),
    ]
    add_def_table(doc, unit_defs)

    # =========================================================================
    # CHAPTER 3: ELECTRICAL HARDWARE AND BOM REFERENCE
    # =========================================================================
    add_chapter_heading(doc, 3, "Electrical Hardware and BOM Reference")

    add_callout(
        doc, "DANGER", "HIGH VOLTAGE MAINS POWER SAFETY",
        "[OWNER] The Creep Testing System connects to 230V AC single-phase mains power. The main protection tier comprising the "
        "Schneider A9N1P04C MCB, LC1E0910M7 contactor, and XB5AS8444 E-stop button physically disconnects the incoming AC line "
        "from the 24V and 5V SMPS power supplies. Always verify that the green indicator lamp is extinguished and SMPS capacitors "
        "have discharged before servicing enclosure electronics."
    )

    add_section_heading(doc, "3.1", "AC Mains Protection & Power Distribution Tier")
    doc.add_paragraph(
        "[OWNER, BOM] The electrical enclosure integrates an industrial protection architecture designed to isolate all drive "
        "and sensor electronics upon trip or emergency stop activation:"
    )
    power_defs = [
        ("AC Mains Infeed", "Single-phase 230V AC, 50 Hz supplied via a Havells 6A 3-pin flat plug top (BOM Item 15) and 3-core 1.5 mm² power cabling (BOM Item 19)."),
        ("Miniature Circuit Breaker (MCB)", "Schneider Acti9 XC60 1P 4A C-curve MCB (A9N1P04C, BOM Item 12). Protects enclosure wiring against overcurrent and short circuits up to 10 kA breaking capacity."),
        ("Main Power Contactor", "Schneider Easy-TeSys LC1E0910M7 3-pole contactor with 230V AC coil (BOM Item 13). Latches AC line power to the power supplies. The coil is interlocked with the Start/Stop buttons and E-stop."),
        ("Emergency Stop Pushbutton", "Schneider Harmony XB5AS8444 40 mm red mushroom-head trigger-action push-turn to release button (BOM Item 11). Opening this contact de-energizes the LC1E contactor coil, physically severing AC power to both SMPS units."),
        ("Operator Pushbuttons", "Schneider Harmony XB5AA31N green push button (NO contact, BOM Item 17) for power ON latching; XB5AA42N red push button (NC contact, BOM Item 16) for normal power shutdown."),
        ("Status Indication", "Schneider Harmony XB7EV03MPN green LED indicator lamp (230V AC, BOM Item 18) wired across the contactor load terminals to indicate an energized bus."),
        ("24V DC Drive SMPS", "Mean Well LRS-150-24 enclosed power supply (24V DC, 6.5A, 156W, BOM Item 9). Powers the Leadshine ELD2 servo drive and the 24V brushless cooling fan."),
        ("5V DC Sensor SMPS", "Mean Well RS-25-5 enclosed power supply (5V DC, 5.0A, 25W, BOM Item 10). Powers the Micro-Epsilon LVDT displacement sensor, load cell conditioner, and signal isolators."),
    ]
    add_def_table(doc, power_defs)

    add_section_heading(doc, "3.2", "Servo Motion Drive Subsystem")
    doc.add_paragraph(
        "[BOM: Items 2, 3, 5, 6, 7] The electromechanical crosshead is driven by a Leadshine closed-loop DC servo subsystem:"
    )
    servo_defs = [
        ("DC Servo Drive", "Leadshine ELD2-RS7010 / ELD2-RS7020B digital DC servo drive (BOM Items 2, 3). Powered by 24V DC. Communicates via RS-485 Modbus RTU at 115200 baud, 8N2, configured as Slave Address 0x01."),
        ("Motor Power Cable", "Leadshine CABLE-RZD1M5-143 (1.5 m, BOM Item 5). Transfers high-current U/V/W motor power phases from driver terminals to the motor stator."),
        ("Motor Encoder Cable", "Leadshine CABLE-BMD1M5-213 (1.5 m, BOM Item 6). Connects differential encoder tracks from the motor rear housing to driver port CN2."),
        ("Control / Modbus Cable", "Leadshine CABLE-TX0M5-LD2(PJ) (0.5 m, BOM Item 7). Routes RS-485 differential signals (A/B) and drive enable lines to the MCU interface board."),
    ]
    add_def_table(doc, servo_defs)

    add_section_heading(doc, "3.3", "Transducer & Sensor Instrumentation")
    doc.add_paragraph(
        "[OWNER, BOM: Items 4, 8] Force and displacement measurement are governed by dedicated precision transducers:"
    )
    sensor_defs = [
        ("Microcontroller", "STMicroelectronics NUCLEO-F446RE development board (BOM Item 4) with ARM Cortex-M4 MCU. Placed on zero-PCB carrier with 2.54 mm dual female headers (BOM Item 28)."),
        ("Displacement Sensor (LVDT)", "Micro-Epsilon induSENSOR DTD-10G8 LVDT displacement transducer with integrated digital signal conditioner (BOM Item 8). Measurement range: 0 to 11 mm. Operates on 5V DC, communicates over RS-485 at 256000 baud (9-bit Even parity)."),
        ("Load Cell Conditioner", "S-type strain gauge load cell coupled to a digital signal conditioning board at I2C slave address 0x17. Load capacity: +/- 5000 N (+/- 5 kN). Connected to STM32 I2C2 port (PB10/PB3)."),
        ("Serial Isolation Modules", "Waveshare rail-mount galvanic isolated TTL-to-RS485 converters (Qty 3, BOM Item 14). Provides 600W surge and optical isolation between MCU UART pins and industrial sensor/drive buses."),
    ]
    add_def_table(doc, sensor_defs)

    add_section_heading(doc, "3.4", "Master Electrical Bill of Materials (BOM)")
    doc.add_paragraph(
        "[CONFIG: Creep Test IIT BHU BOM Electricals.xlsx] The following master table incorporates all 38 electrical and "
        "hardware components procured and installed in the IIT BHU Creep testing machine:"
    )
    bom_data = load_electrical_bom(bom_path)
    if bom_data:
        add_header_table(
            doc,
            ["Item", "Part Name & Model", "Purpose / Technical Spec", "Manufacturer", "Qty", "Procurement Supplier"],
            bom_data,
            col_widths=[Inches(0.45), Inches(1.50), Inches(1.62), Inches(1.00), Inches(0.40), Inches(1.30)]
        )
    else:
        doc.add_paragraph("[UNKNOWN] Master BOM file could not be parsed. Verify path to Creep Test IIT BHU BOM Electricals.xlsx.")

    # =========================================================================
    # CHAPTER 4: EMBEDDED FIRMWARE GUIDE (STM32F446RE)
    # =========================================================================
    add_chapter_heading(doc, 4, "Embedded Firmware Guide (STM32F446RE)")

    add_callout(
        doc, "DANGER", "EMBEDDED KILL SWITCH & MODBUS ARBITRATION",
        "[CODE: creep_firmware.c:263-275] The firmware monitors the PB4 kill switch inside the main loop. When pulled LOW, "
        "it immediately dispatches a Modbus stop frame to the Leadshine drive and outputs 'KILL\\r\\n' to the PC. "
        "Never block the main loop with HAL_Delay() outside the designated 5 ms Modbus inter-frame spacing, as doing so "
        "delays emergency stop reaction time."
    )

    add_section_heading(doc, "4.1", "Microcontroller Configuration & Clock Tree")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:710-736, Creep_lc_ds.ioc] The controller firmware executes on an STM32F446RET6 (64-pin LQFP, "
        "512 KB Flash, 128 KB SRAM). The clock tree is driven by the internal 16 MHz High-Speed Internal (HSI) RC oscillator:"
    )
    clock_defs = [
        ("Oscillator Source", "Internal HSI RC oscillator (16 MHz) with factory calibration default."),
        ("PLL Multipliers", "PLLM = 16 (1 MHz input to VCO), PLLN = 336 (336 MHz VCO output), PLLP = 4 (SYSCLK divider)."),
        ("SYSCLK Frequency", "SYSCLK = 84 MHz (336 MHz / 4). Provides balanced performance and low power consumption."),
        ("Bus Clock Dividers", "AHB Prescaler = DIV1 (HCLK = 84 MHz); APB1 Prescaler = DIV2 (PCLK1 = 42 MHz); APB2 Prescaler = DIV1 (PCLK2 = 84 MHz)."),
        ("Flash Latency", "FLASH_LATENCY_2 (2 Wait States) required for reliable 84 MHz execution at 3.3V."),
    ]
    add_def_table(doc, clock_defs)

    add_section_heading(doc, "4.2", "Peripheral Pin Map & Interrupt Hierarchy")
    doc.add_paragraph(
        "[CODE: stm32f4xx_hal_msp.c, creep_firmware.c:594-599] Hardware pins and peripheral interrupt priority levels are "
        "carefully structured to eliminate data corruption at high baud rates:"
    )
    pin_matrix = [
        ["USART1 TX", "PA9", "Alternate Function 7", "None", "Modbus RTU TX to Leadshine drive (115200 8N2)."],
        ["USART1 RX", "PA10", "Alternate Function 7", "DMA2_Stream2_Ch4", "Modbus response reception for encoder homing feedback."],
        ["USART2 TX", "PA2", "Alternate Function 7", "None", "USB-VCP telemetry stream to host PC (115200 8N1)."],
        ["USART2 RX", "PA3", "Alternate Function 7", "IT (Priority 3,0)", "Host command line accumulator into 8-slot FIFO queue."],
        ["USART3 TX", "PC10", "Alternate Function 7", "None", "Binary poll requests to Micro-Epsilon LVDT (256000 9-bit Even)."],
        ["USART3 RX", "PC11", "Alternate Function 7", "IT (Priority 0,0)", "High-speed LVDT response frame byte accumulator."],
        ["I2C2 SCL", "PB10", "Alternate Function 4", "None", "I2C clock line to Load Cell conditioner (100 kHz standard mode)."],
        ["I2C2 SDA", "PB3", "Alternate Function 4", "None", "I2C data line to Load Cell conditioner (7-bit address 0x17)."],
        ["Kill Switch", "PB4", "GPIO Input", "PULLUP (Active LOW)", "Emergency kill switch hardware input. Polled at loop rate."],
        ["User LED", "PA5", "GPIO Output", "Push-Pull", "LD2 green indicator on Nucleo-F446RE board."],
    ]
    add_header_table(doc, ["Peripheral / Function", "Port / Pin", "Mode / Alternate", "DMA / IRQ Priority", "Description / Destination"], pin_matrix,
                     col_widths=[Inches(1.2), Inches(0.8), Inches(1.3), Inches(1.2), Inches(1.77)])

    doc.add_paragraph(
        "[CODE: creep_firmware.c:594-599] Interrupt priorities are assigned to prevent USART3 UART Overrun Errors (ORE):"
    )
    irq_defs = [
        ("USART3_IRQn (Priority 0, 0)", "Highest interrupt priority. Micro-Epsilon LVDT streams at 256,000 baud (approx 25.6 kB/s). Any interrupt latency causes an overrun error. Serviced immediately."),
        ("USART1_IRQn & DMA2 (Priority 1, 0)", "High priority. Handles DMA receive-to-idle interrupts for motor encoder responses."),
        ("I2C2_EV_IRQn & ER (Priority 2, 0)", "Medium priority. Manages non-blocking load cell I2C state transitions."),
        ("USART2_IRQn (Priority 3, 0)", "Lowest priority. Collects host PC commands and transmits 20 Hz telemetry strings."),
    ]
    add_def_table(doc, irq_defs)

    add_section_heading(doc, "4.3", "Leadshine Modbus RTU Protocol Engine")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:170-257, 606-613] Motor control commands use standard Modbus RTU with CRC-16 polynomial 0xA001. "
        "The firmware interacts with Leadshine ELD2 drive holding registers:"
    )
    modbus_defs = [
        ("Slave Node Address", "Slave Address = 0x01 (Leadshine factory default for RS-485)."),
        ("Framing Format", "115,200 baud, 8 data bits, no parity, 2 stop bits (8N2). Modbus RTU standard specifies 2 stop bits when parity is absent."),
        ("Start Command Burst", "Leadshine_Send_Start(vel) transmits a burst of 5 sequential Modbus frames (Function Code 0x06): Operation Mode (0x6200 = 0x0002), Velocity (0x6203 = signed int16), Acceleration (0x6204 = current_acc), Deceleration (0x6205 = current_dec), Control Word (0x6002 = 0x0010 to start)."),
        ("Live Velocity Update", "Leadshine_Send_VelOnly(vel) writes only register 0x6203, permitting on-the-fly crosshead speed adjustments without resetting acceleration ramps."),
        ("Stop Command", "Leadshine_Send_Stop() writes 0x0040 to register 0x6002, commanding an immediate deceleration to zero RPM."),
        ("Encoder Polling Frame", "Process_Encoder() transmits Function Code 0x03 frame: [0x01, 0x03, 0x60, 0x2C, 0x00, 0x02, CRC_L, CRC_H] to read 32-bit encoder counts at register 0x602C."),
        ("Bus Arbitration", "Variable encoder_bus_busy = 1 locks out encoder polling during motor command transmissions. A 100 ms timeout releases the lock if responses drop."),
    ]
    add_def_table(doc, modbus_defs)

    add_section_heading(doc, "4.4", "Micro-Epsilon LVDT Proprietary Protocol")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:365-422, OWNER] The Micro-Epsilon induSENSOR DTD-10G8 transducer communicates over USART3 "
        "at 256,000 baud with 9-bit word length and Even parity:"
    )
    doc.add_paragraph(
        "- Request Frame (6 bytes): {0x10, 0x7E, 0x01, 0x4C, 0xCB, 0x16} transmitted at 20 Hz (every 50 ms).\n"
        "- Response Frame (17 bytes): Starts with SOF header {0x68, 0x0B, 0x0B, 0x68} and terminates with EOF {0x16}.\n"
        "- Checksum: Byte [15] is the 8-bit arithmetic sum of payload bytes [4..14].\n"
        "- Value Unpacking: Bytes [11..14] contain the IEEE-754 32-bit float representing calibrated displacement in millimetres.\n"
        "- Mechanical Tare Offset: [OWNER] Firmware subtracts a hard-coded offset: g_displacement_mm = scaled_val - (-6.0f). "
        "This -6.0 mm baseline is an intentional design choice reflecting the physical fixture resting position."
    )

    add_section_heading(doc, "4.5", "Load Cell I2C2 Non-Blocking State Machine")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:425-455, 531-561, OWNER] The S-type load cell signal conditioner connects to I2C2 on PB10/PB3 "
        "(slave address 0x17). To prevent blocking the main loop during sensor conversion, a 4-state asynchronous engine is used:"
    )
    i2c_states = [
        ("LC_IDLE", "Idle state. Every 100 ms (10 Hz), firmware issues non-blocking HAL_I2C_Master_Transmit_IT(&hi2c2, 0x17<<1, 0x01, 1). If successful, state advances to LC_TX_BUSY."),
        ("LC_TX_BUSY", "Waiting for I2C write transmission to complete. Handled by HAL_I2C_MasterTxCpltCallback(), which captures start timestamp lc_proc_start = HAL_GetTick() and transitions to LC_WAIT_SENSOR."),
        ("LC_WAIT_SENSOR", "Wait state. Firmware yields execution in main loop until (HAL_GetTick() - lc_proc_start >= 30 ms), satisfying the sensor ADC conversion time. It then launches non-blocking read HAL_I2C_Master_Receive_IT(&hi2c2, 0x17<<1, buf, 4) and transitions to LC_RX_BUSY."),
        ("LC_RX_BUSY", "Waiting for 4-byte read completion. Handled by HAL_I2C_MasterRxCpltCallback(), which unpacks bytes [0..3] into union as a little-endian float in kg (g_load_kg), flags g_load_updated = true, and resets state to LC_IDLE."),
        ("Error Recovery", "HAL_I2C_ErrorCallback() intercepts bus NACKs or arbitration errors and resets state immediately to LC_IDLE, preventing controller deadlock."),
    ]
    add_def_table(doc, i2c_states)

    add_section_heading(doc, "4.6", "Safety Routines: Kill Switch & Stall Detection")
    doc.add_paragraph(
        "[CODE: creep_firmware.c:263-275, 669-686] Two independent safety routines execute within the main while(1) loop:"
    )
    doc.add_paragraph(
        "1. Emergency Kill Switch (Check_Kill_Switch):\n"
        "   - Reads PB4 via HAL_GPIO_ReadPin. If GPIO_PIN_RESET (active LOW):\n"
        "   - Immediately sets kill_active = true and motor_state = MOTOR_IDLE.\n"
        "   - Calls Leadshine_Send_Stop() to halt the servo motor.\n"
        "   - Transmits 'KILL\\r\\n' string to the host PC via USART2.\n"
        "   - Blocks all subsequent motor motion commands in Process_Commands() until PB4 returns HIGH.\n\n"
        "2. Closed-Loop Stall Detection:\n"
        "   - When motor_state == MOTOR_RUNNING and velocity != 0, evaluates encoder position every 2.0 seconds (2000 ms).\n"
        "   - Calculates delta: diff = abs(g_encoder_position - last_stall_pos).\n"
        "   - If diff < 10 encoder counts (motor commanded but crosshead mechanically blocked):\n"
        "   - Immediately calls Leadshine_Send_Stop() and sets motor_state = MOTOR_IDLE.\n"
        "   - Transmits 'ERR:STALL\\r\\n' over USART2 to alert the host PC."
    )

    add_section_heading(doc, "4.7", "Firmware Toolchain, Build & Flashing Procedure")
    doc.add_paragraph(
        "[CONFIG: Creep_lc_ds.ioc, firmware files.zip] The firmware project is maintained under STM32CubeIDE:"
    )
    doc.add_paragraph(
        "- Toolchain: STM32CubeIDE v1.15.0 or later with GNU Arm Embedded Toolchain (arm-none-eabi-gcc 12.3.rel1).\n"
        "- Firmware Package: STM32Cube FW_F4 V1.28.3.\n"
        "- Source Location: The complete project archive lives in 'firmware files.zip' (Creep_lc_ds). Extract to workspace.\n"
        "- Debug Probe: ST-Link/V2-1 onboard the Nucleo board via Mini-USB connector CN1.\n"
        "- Build Procedure: Open STM32CubeIDE -> File -> Import -> Existing Projects into Workspace -> Select Creep_lc_ds -> Project -> Build All.\n"
        "- Flash Procedure: Run -> Debug As -> STM32 C/C++ Application. Alternatively, flash the generated binary Creep_lc_ds.bin via STM32CubeProgrammer over SWD."
    )

    # =========================================================================
    # CHAPTER 5: SOFTWARE (GUI) ARCHITECTURE AND DATA PIPELINE
    # =========================================================================
    add_chapter_heading(doc, 5, "Software (GUI) Architecture and Data Pipeline")

    add_callout(
        doc, "NOTE", "INDUSTRIAL DESKTOP CONTROL ARCHITECTURE",
        "Insitumicron Creep GUI v1.1.0 is built on PySide6 (Qt for Python) and pyqtgraph. It provides industrial-grade "
        "instrumentation control, specimen geometry management, persistent crash recovery, and ASTM E139 compliant "
        "creep strain analysis."
    )

    add_section_heading(doc, "5.1", "Composition Root & Wiring Architecture")
    doc.add_paragraph(
        "[CODE: main.py, gui.py:350-510] The application composition root is centralized in InsituMicronGUI (gui.py). "
        "The initialization sequence strictly enforces panel, worker, and controller instantiation order:"
    )
    init_steps = [
        ("1. DPI Counter-Scaling", "main.py sets QT_AUTO_SCREEN_SCALE_FACTOR='1' and QT_SCALE_FACTOR='0.6667' prior to QApplication creation. This neutralizes 150% Windows scaling, ensuring identical UI rendering across lab laptops and monitors."),
        ("2. Logging Initialization", "logging_config.setup_logging() initializes the 5 MB rotating log handler before UI components load."),
        ("3. Transport & Worker Creation", "SerialHandler instantiated. DataWorker instantiated and wired to SerialHandler.data_received signal."),
        ("4. Panel Instantiation", "UI panels created: ConnectionPanel, SamplePanel, UniaxialMotorControlPanel, SensorDisplayPanel, TestDashboardPanel, AnalysisReportingPanel."),
        ("5. Controller Extraction", "Controllers instantiated: ErrorManager (3s debounce), PresetPositionController (10 load presets), RecordingController, GraphController, CaptureController."),
        ("6. Signal-Slot Interconnect", "MainWindow wires sensor signals (DataWorker.ui_update -> SensorDisplayPanel, DataWorker.plot_update -> TestDashboardPanel, SerialHandler.connection_status_changed -> ConnectionPanel)."),
        ("7. Crash Recovery Inspection", "MainWindow invokes check_crash_recovery(). If current_test_session.json exists, prompts operator to resume interrupted test."),
    ]
    add_def_table(doc, init_steps)

    add_section_heading(doc, "5.2", "DataWorker Signal-Slot Network")
    doc.add_paragraph(
        "[CODE: data_worker.py:83-91, 255-274] Cross-thread telemetry distribution relies on Qt's meta-object signal system:"
    )
    signal_table = [
        ["ui_update", "dict {load_n, disp_mm, max_disp, zero_load, zero_disp}", "DataWorker", "SensorDisplayPanel", "~30 Hz (33 ms throttle)"],
        ["plot_update", "dict {time, load, disp, stress, strain}", "DataWorker", "TestDashboardPanel", "2 Hz (500 ms throttle)"],
        ["overload_detected", "str (raw message)", "DataWorker", "MainWindow / ErrorManager", "Async upon fault event"],
        ["encoder_updated", "int (raw encoder counts)", "DataWorker", "PresetPositionController", "20 Hz (homing only)"],
        ["recording_error", "str (error description)", "DataWorker", "MainWindow (Critical Dialog)", "Async on CSV write fail"],
        ["connection_status_changed", "bool, str", "SerialHandler", "ConnectionPanel", "Async upon connect/drop"],
    ]
    add_header_table(doc, ["Signal Name", "Payload Structure", "Emitter", "Receiver", "Emission Rate / Condition"], signal_table,
                     col_widths=[Inches(1.6), Inches(1.8), Inches(1.0), Inches(1.1), Inches(0.77)])

    add_section_heading(doc, "5.3", "Streaming CSV & Excel Recording Pipeline")
    doc.add_paragraph(
        "[CODE: data_worker.py:23-81, 334-361, controllers.py:570-650] The recording subsystem is optimized for data integrity "
        "over thousands of hours of continuous creep testing:"
    )
    rec_steps = [
        ("Test Session Directory", "Upon RecordingController.start_record(), creates timestamped folder '{output_folder}/{sample_id}_{YYYYMMDD_HHMMSS}/'."),
        ("CSV File Initialization", "CSVWriter.open_file() creates 'test_result(csv format).csv' with headers: ['Time(s)', 'Load(N)', 'Disp(mm)']."),
        ("Physical Disk Flushes (fsync)", "After every row write, write_row() executes self.csv_file.flush() and os.fsync(self.csv_file.fileno()). This forces Windows to commit dirty cache pages to physical media, guaranteeing zero data loss on unexpected power cut."),
        ("Background Thread Loop", "The _recording_loop() executes on a daemon threading.Thread. Re-evaluates self._sampling_rate dynamically every cycle: interval_s = 3600.0 / rate. Sleeps in 100 ms slices for rapid cancel response."),
        ("Post-Test Excel Export", "Upon stop_record(), ExcelExportWorker executes on a background QThread. Converts CSV data into a professional styled .xlsx workbook containing specimen metadata, applied stress, test temperature, and mechanical results."),
    ]
    add_def_table(doc, rec_steps)

    add_section_heading(doc, "5.4", "Crash Recovery & Session Persistence")
    doc.add_paragraph(
        "[CODE: test_recovery.py, gui.py:726-794] The crash recovery system protects long-duration creep tests against PC crashes, "
        "Windows updates, or accidental GUI termination:"
    )
    doc.add_paragraph(
        "- Session State Capture: When recording starts, TestSessionManager.save_session() writes 'current_test_session.json' "
        "containing: start_time_epoch, file_path, tare_load, tare_disp, max_disp, sampling_rate, and sample_data.\n"
        "- Startup Recovery Prompt: Upon next GUI launch, check_crash_recovery() detects the active session file and displays "
        "a QMessageBox asking whether to resume the interrupted test.\n"
        "- Test Resumption: If approved, DataWorker.resume_recording() re-opens the existing CSV in append mode ('a'), restores "
        "the exact relative start epoch, restores software tare offsets, and restarts the background recording loop without data gaps.\n"
        "- Session Cleanup: When a test is stopped normally, TestSessionManager.mark_completed() safely removes the session JSON."
    )

    add_section_heading(doc, "5.5", "Hardware Configuration Boundaries")
    doc.add_paragraph(
        "[CONFIG: config/machine_config.json, machine_config.py] Machine hardware constraints are isolated in JSON configuration "
        "and exposed via static accessors in MCfg:"
    )
    cfg_defs = [
        ("Motor Speed Limits", "motor.max_rpm = 1500, motor.min_rpm = -1500. Hard-clamps user velocity inputs."),
        ("Load Cell Capacity", "load_cell.capacity_n = 491.0 N (50 kg rating). Note: IIT BHU system uses +/- 5000 N sensor."),
        ("Displacement Limits", "displacement.upper_limit_mm = 25.0, displacement.lower_limit_mm = -1.0. Note: IIT BHU sensor stroke is 0 to 11 mm."),
        ("Crosshead Travel Speed", "crosshead.max_speed_mm_per_sec = 4.0, default_return_speed_mm_per_sec = 4.0."),
        ("Windows Power Management", "[CODE: power_management.py] WindowsPowerManager.prevent_sleep() invokes Win32 API SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED) to prevent PC sleep during test."),
    ]
    add_def_table(doc, cfg_defs)

    add_section_heading(doc, "5.6", "Analysis Engines & PDF Reporting")
    doc.add_paragraph(
        "[CODE: execution/creep_analysis.py, execution/material_analysis.py, execution/pdf_reporter.py] The execution/ package "
        "hosts pure-math analysis engines compliant with international standards:"
    )
    doc.add_paragraph(
        "1. Creep & Strain Rate Engine (creep_analysis.py):\n"
        "   - Compliant with ASTM E139 principles for creep strain analysis.\n"
        "   - Evaluates primary creep deceleration, tertiary creep acceleration, and specimen rupture detection.\n"
        "   - Implements a rolling-window linear regression across the holding window to compute steady-state secondary "
        "creep rate in %/hour and 1/second, reporting the goodness of fit (R-squared).\n\n"
        "2. Tensile Analysis Engine (material_analysis.py):\n"
        "   - Converts Load/Displacement to engineering Stress (MPa) and Strain (mm/mm).\n"
        "   - Strips initial toe region, performs rolling R-squared scan to find linear elastic modulus, computes 0.2% yield offset, "
        "ultimate tensile strength (UTS), and fracture strain.\n\n"
        "3. Automated PDF Reporter (pdf_reporter.py):\n"
        "   - ReportLab SimpleDocTemplate generator producing structured engineering reports.\n"
        "   - Integrates InsituMicron corporate header logo, specimen geometry metadata, mechanical properties table, and "
        "high-resolution pyqtgraph vector plot exports."
    )

    add_section_heading(doc, "5.7", "PyInstaller Packaging & Inno Setup Release")
    doc.add_paragraph(
        "[CONFIG: build.spec, installer.iss] Producing a production installer for customer delivery requires two deterministic steps:"
    )
    doc.add_paragraph(
        "Step 1: PyInstaller Compilation\n"
        "Execute from repository root: pyinstaller --clean build.spec\n"
        "Outputs onedir executable bundle to dist/InsituMicronGUI/. Resources, licenses, and execution package are placed into "
        "dist/InsituMicronGUI/_internal/.\n\n"
        "Step 2: Inno Setup Compilation\n"
        "Compile installer.iss using Inno Setup Compiler 6.7.0. Produces single-file setup installer: "
        "Output/Insitumicron_Creep_GUI_v1.1.0_Setup.exe.\n"
        "- Bundles ST-Link VCP driver installer (drivers/stsw-link009/dpinst_amd64.exe) and executes it silently (/q /se).\n"
        "- Sets {app} folder permissions to 'users-modify' so standard non-admin lab operators can write settings.json and logs."
    )

    # =========================================================================
    # CHAPTER 6: OPERATIONS, RUNBOOKS AND FIELD PROCEDURES
    # =========================================================================
    add_chapter_heading(doc, 6, "Operations, Runbooks and Field Procedures")

    add_callout(
        doc, "WARNING", "OPERATIONAL SAFETY PROTOCOL",
        "Never mount a test specimen while the servo drive is in an active travel state. Always set velocity to 0 or press "
        "the red Stop button before inserting fingers between crosshead grip fixtures."
    )

    add_section_heading(doc, "6.1", "Runbook 1: Cold System Startup & Initialization")
    doc.add_paragraph(
        "Purpose: Energize electrical enclosure and establish communication with host PC."
    )
    rb1_steps = [
        ("Step 1: Verify E-Stop Status", "Confirm the Schneider red mushroom E-stop button (XB5AS8444) is pulled out in released position. Confirm 4A MCB is ON."),
        ("Step 2: Energize AC Contactor", "Press the green Start pushbutton on the front panel. Contactor LC1E0910M7 latches ON; green indicator lamp illuminates. 24V and 5V SMPS supplies energize."),
        ("Step 3: Connect USB Interface", "Connect the USB cable from the enclosure interface panel to a USB 3.0 port on the host PC."),
        ("Step 4: Launch Software", "Double-click 'Insitumicron Creep GUI' desktop icon (or execute python main.py)."),
        ("Step 5: Verify Auto-Connection", "The ConnectionPanel automatically scans for STMicroelectronics USB VID 0x0483. The status indicator displays 'Connected to COMx @ 115200' in green. Sensor readouts display live force and displacement."),
    ]
    add_def_table(doc, rb1_steps)

    add_section_heading(doc, "6.2", "Runbook 2: Specimen Fixturing & Sensor Zeroing (Tare)")
    doc.add_paragraph(
        "Purpose: Install specimen and establish true baseline zeroes for force and displacement."
    )
    rb2_steps = [
        ("Step 1: Jog Crosshead to Loading Position", "In UniaxialMotorControlPanel, enter safe jogging speed (e.g. 1.0 mm/sec). Click 'Go to Load' to travel to the pre-configured preset position."),
        ("Step 2: Mount Upper Grip", "Fasten specimen into upper crosshead grip fixture. Ensure alignment pin is centered."),
        ("Step 3: Zero Load Cell (Software Tare)", "With lower grip unfastened (zero load on specimen), click 'Tare Load' on SensorDisplayPanel. Live Load displays '0.000 N'."),
        ("Step 4: Clamp Lower Grip", "Fasten lower grip. Apply slight pre-tension if specified by test method."),
        ("Step 5: Zero Displacement Sensor", "Adjust LVDT core if near mechanical travel limits. Click 'Tare Disp' on SensorDisplayPanel. Live Disp displays '0.0000 mm'."),
        ("Step 6: Enter Specimen Parameters", "In SamplePanel, select Geometry (Rectangular / Circular), enter Width/Thickness or Diameter, and Gauge Length (mm). Enter Target Stress (MPa) and Dead Weight (kg)."),
    ]
    add_def_table(doc, rb2_steps)

    add_section_heading(doc, "6.3", "Runbook 3: Standard Long-Duration Creep Test Runbook")
    doc.add_paragraph(
        "Purpose: Execute sustained load creep test with automated data logging."
    )
    rb3_steps = [
        ("Step 1: Configure Output Folder", "In Test Configuration, click 'Browse' and select destination data directory."),
        ("Step 2: Configure Sampling Rate", "In SensorDisplayPanel, enter Sampling Rate in samples per hour (e.g. 20 for 1 sample every 3 min; 120 for 1 sample every 30 sec)."),
        ("Step 3: Select Save Options", "Check 'Save Sensor Data (.csv/.xlsx)'. Uncheck 'Save Camera Images' (camera excluded in current build)."),
        ("Step 4: Apply Sustained Dead Load", "Apply dead weights to the load hanger or engage servo hold mode."),
        ("Step 5: Click Start Recording", "Click 'Start Rec' on SensorDisplayPanel. Test timer begins incrementing; status changes to 'RECORDING'. WindowsPowerManager prevents PC standby."),
        ("Step 6: Monitor Holding Window", "TestDashboardPanel displays live Creep Strain (%) vs Time (hr) curve."),
        ("Step 7: Terminate Test", "Upon specimen rupture or completed duration, click 'Stop Rec'. ExcelExportWorker generates 'test_results.xlsx' in the session directory."),
    ]
    add_def_table(doc, rb3_steps)

    add_section_heading(doc, "6.4", "Runbook 4: Emergency Stop & Fault Recovery")
    doc.add_paragraph(
        "Purpose: Safe shutdown and recovery after an E-stop activation, kill switch trip, or motor stall."
    )
    rb4_steps = [
        ("Step 1: Emergency Actuation", "In the event of motor runaway or overload, hit the physical red mushroom E-stop button or click 'STOP' in the GUI."),
        ("Step 2: Observe Electrical Cutoff", "The LC1E contactor drops out instantly, cutting 24V power to the servo drive. STM32 PB4 transitions LOW and outputs 'KILL\\r\\n'. Motor stops."),
        ("Step 3: Clear Mechanical Obstruction", "Inspect crosshead, specimen grips, and limit switches. Clear any foreign objects or jammed mechanics."),
        ("Step 4: Reset Physical E-Stop", "Rotate the mushroom E-stop button clockwise until it pops out into released position."),
        ("Step 5: Re-energize Contactor", "Press the green Start button on the electrical enclosure. Contactor latches; indicator lamp illuminates."),
        ("Step 6: Clear Software State", "In GUI, status returns from 'KILL' to 'IDLE'. Click 'STOP' once to ensure controller state reset. Test motion at low speed (0.5 mm/sec)."),
    ]
    add_def_table(doc, rb4_steps)

    add_section_heading(doc, "6.5", "Runbook 5: USB Disconnect & Re-synchronization")
    doc.add_paragraph(
        "Purpose: Automatic and manual recovery when USB communications drop mid-test."
    )
    rb5_steps = [
        ("Step 1: Automatic Detection", "If USB cable drops or controller goes silent for > 1.2s, SerialHandler detects drop, logs warning, and initiates background auto-reconnect loop."),
        ("Step 2: Recording Continuity", "DataWorker continues recording loop; if disconnected, snapshots pause gracefully without corrupting CSV headers."),
        ("Step 3: Physical Cable Check", "If auto-reconnect does not succeed within 10s, inspect USB cable connections on PC and enclosure."),
        ("Step 4: Re-enumeration & Resync", "Once port re-appears, SerialHandler re-opens COM port. DataWorker discards initial 3.0s boot packets to allow load conditioner settling, then resumes normal data flow."),
    ]
    add_def_table(doc, rb5_steps)

    add_section_heading(doc, "6.6", "Runbook 6: Crash Recovery & Test Resumption")
    doc.add_paragraph(
        "Purpose: Resume a long-duration creep test after unexpected PC reboot or application crash."
    )
    rb6_steps = [
        ("Step 1: Re-launch Application", "Start Insitumicron Creep GUI."),
        ("Step 2: Acknowledge Recovery Dialog", "A modal popup displays: 'Crash Recovery: An active creep test was interrupted! Would you like to resume recording?'."),
        ("Step 3: Click 'Yes' to Resume", "Click Yes. DataWorker loads current_test_session.json, re-opens CSV in append mode, restores previous zero offsets and test duration, and resumes recording."),
        ("Step 4: Verify Data Continuity", "Open destination folder; confirm new timestamps append seamlessly without overwriting prior records."),
    ]
    add_def_table(doc, rb6_steps)

    add_section_heading(doc, "6.7", "Runbook 7: Comprehensive Troubleshooting Matrix")
    doc.add_paragraph(
        "[CODE, OWNER] Symptom-cause-resolution matrix for common field failures:"
    )
    trouble_data = [
        ["ConnectionPanel shows 'Disconnected'", "USB cable loose, driver uninstalled, or 24V/5V contactor not energized.", "Confirm enclosure green lamp ON. Re-seat USB cable. Check Device Manager for STLink VCP (VID 0x0483)."],
        ["Displacement reads 0.0000 mm constant", "LVDT RS-485 cable disconnected, or Waveshare isolator unpowered.", "Verify 5V SMPS output. Check RS-485 A/B wiring between LVDT and USART3 isolator (PC10/PC11)."],
        ["Load reads constant 0.000 N or NaN", "I2C2 bus disconnected or slave address mismatch.", "Confirm load conditioner wired to PB10 (SCL) and PB3 (SDA). Verify pull-up resistors on I2C bus."],
        ["Motor does not move on 'START'", "PB4 kill switch input pulled LOW, or Modbus RS-485 line inverted.", "Check PB4 voltage (must be 3.3V). Swap RS-485 A/B lines on USART1 isolator (PA9/PA10)."],
        ["GUI reports 'ERR:STALL'", "Mechanical load stage jammed, or motor encoder cable disconnected.", "Inspect ballscrew and guide rails. Verify Leadshine encoder cable CABLE-BMD1M5-213 securely fastened."],
        ["Load spikes during motor jog", "Electromagnetic noise coupling from motor cables into load cell lines.", "Verify shielded cabling (BOM Item 20) and ensure earth ground is bonded to enclosure chassis."],
        ["'CSV write failed' popup", "Disk full, or CSV file locked open by Microsoft Excel.", "Close Microsoft Excel if viewing test CSV. Ensure target disk has free space."],
    ]
    add_header_table(doc, ["Symptom / Error", "Probable Root Cause", "Step-by-Step Resolution"], trouble_data,
                     col_widths=[Inches(1.8), Inches(1.8), Inches(2.67)])

    # =========================================================================
    # CHAPTER 7: FUNCTIONAL SAFETY AND RISK REGISTER
    # =========================================================================
    add_chapter_heading(doc, 7, "Functional Safety and Risk Register")

    add_callout(
        doc, "DANGER", "CRITICAL SAFETY RISK DISCLOSURE",
        "The following risk register prioritizes FUNCTIONAL SAFETY items first. Engineering successors must not modify "
        "motor drive parameters or safety limits without reviewing the mitigations detailed below."
    )

    add_section_heading(doc, "7.1", "Prioritized Known Issues & Risk Register")
    doc.add_paragraph(
        "Each risk is categorized by severity (CRITICAL, HIGH, MEDIUM, LOW) and class (FUNCTIONAL SAFETY, RELIABILITY, DATA INTEGRITY):"
    )
    risk_data = [
        ["RSK-01", "Firmware", "Polled Kill Switch on PB4 (No EXTI)", "If main loop stalls on Modbus delay, E-stop reaction delayed.", "PB4 configured as polled input, not external interrupt.", "Keep Modbus delays <= 5ms; migrate PB4 to EXTI interrupt in next revision.", "CRITICAL", "FUNCTIONAL SAFETY", "[CODE]"],
        ["RSK-02", "Firmware", "Absence of Hardware Watchdog (IWDG)", "If MCU firmware hangs on bus error, motor state unmanaged.", "IWDG/WWDG not initialized in STM32 Cube project.", "Contactor E-stop physically cuts AC power independently of MCU.", "HIGH", "FUNCTIONAL SAFETY", "[CODE]"],
        ["RSK-03", "Software", "Config Drift: machine_config vs Firmware", "Firmware clamps motor to 1500 RPM; config may differ.", "Limits defined independently in C macros and JSON file.", "Keep config/machine_config.json motor max_rpm set to 1500.", "HIGH", "FUNCTIONAL SAFETY", "[CODE]"],
        ["RSK-04", "Software", "Per-Row fsync() Disk Wear", "High sampling rates with os.fsync() cause flash wear.", "CSVWriter forces physical sync on every write for resilience.", "Limit creep test sampling rates to <= 120 samples/hour.", "MEDIUM", "RELIABILITY", "[CODE]"],
        ["RSK-05", "Software", "Session File in Source Root", "In frozen install, Program Files write permissions required.", "test_recovery.py uses dirname(__file__) instead of APPDATA.", "installer.iss grants 'users-modify' on {app}; migrate to APPDATA.", "MEDIUM", "RELIABILITY", "[CODE]"],
        ["RSK-06", "Software", "Direct Worker Call Thread Violation", "GUI thread calls request_start_recording directly.", "Violation of pure Signal-Slot cross-thread boundary rule.", "Worker runs loop in background thread; migrate to Qt Signal queue.", "LOW", "RELIABILITY", "[CODE]"],
        ["RSK-07", "Firmware", "Hardcoded LVDT Offset (-6.0 mm)", "If fixture mechanical geometry changes, LVDT tare drifts.", "-6.0 mm baseline hardcoded in firmware source.", "[OWNER] Intended mechanical baseline; update macro if fixture changes.", "LOW", "DATA INTEGRITY", "[OWNER]"],
    ]
    add_header_table(
        doc,
        ["ID", "Subsystem", "Title / Defect", "Operational Impact", "Root Cause", "Mitigation / Fix", "Severity", "Class", "Tag"],
        risk_data,
        col_widths=[Inches(0.5), Inches(0.7), Inches(1.1), Inches(1.1), Inches(1.0), Inches(1.1), Inches(0.5), Inches(0.7), Inches(0.4)]
    )

    # =========================================================================
    # CHAPTER 8: ENGINEERING DECISION LOG AND TECHNICAL RATIONALE
    # =========================================================================
    add_chapter_heading(doc, 8, "Engineering Decision Log and Technical Rationale")

    add_callout(
        doc, "NOTE", "PRESERVING INSTITUTIONAL MEMORY",
        "This chapter captures WHY critical technical decisions were made during development. Successors must consult "
        "these rationales before refactoring core communication or filtering architectures."
    )

    decisions = [
        ("DEC-01: Physical Load Cell on I2C2 instead of I2C1",
         "Initial firmware header comments listed I2C1 (PB6/PB7). During physical PCB integration, I2C2 (PB10/PB3) was chosen to resolve routing congestion near the ST-Link header. Runtime firmware was updated to hi2c2 while header comments remained unedited. Verified: I2C2 is the physical bus."),
        ("DEC-02: Hard-Coded LVDT -6.0 mm Displacement Tare Offset",
         "The Micro-Epsilon LVDT outputs displacement relative to its internal optical scale. When the crosshead rests at its lower travel mechanical stop, the sensor reads approximately +6.0 mm. A hard-coded offset of -6.0 mm was placed in creep_firmware.c to establish an intuitive 0.0 mm baseline at rest."),
        ("DEC-03: 3-Sample Median Filter on Force Channel",
         "The load cell signal conditioner exhibited sporadic 1-sample EMI spikes from servo motor PWM switching. A 3-sample median filter was implemented in data_worker.py. It completely eliminates single-sample impulse noise without introducing group delay or attenuating true mechanical response."),
        ("DEC-04: Asymmetric Polling Rates (20 Hz Telemetry vs 10 Hz Load Cell)",
         "The load cell ADC requires 30 ms conversion time (limiting poll rate to 10 Hz), whereas the LVDT transducer easily streams at 20 Hz. Telemetry was set to 20 Hz to ensure smooth real-time crosshead displacement feedback; load readings repeat across 2 consecutive frames with negligible impact on creep testing."),
        ("DEC-05: Real-Time Row-by-Row fsync() Disk Persistence",
         "Standard operating system file buffering delays physical disk writes by tens of seconds. In laboratory environments with grid instability, an unexpected power cut lost the final minutes of test data. Forcing os.fsync() on every row guarantees that every captured sample is committed to non-volatile storage."),
        ("DEC-06: Windows Thread Execution State Assertion",
         "Creep tests execute unattended for hundreds of hours. Windows default power plans enter sleep mode after 30 minutes of inactivity, terminating USB communications. WindowsPowerManager asserts ES_SYSTEM_REQUIRED and ES_AWAYMODE_REQUIRED to force Windows awake while allowing displays to power down."),
        ("DEC-07: Exclusion of Camera from Hardware Scope",
         "While earlier tensile test benches integrated FLIR Spinnaker optical vision, the current creep test deployment at IIT BHU relies on mechanical dead-weight and LVDT displacement extensometry. Camera hardware and drivers are formally excluded from this build."),
    ]
    add_def_table(doc, decisions)

    # =========================================================================
    # CHAPTER 9: ROADMAP, CLEANUP AND HANDOVER VERIFICATION
    # =========================================================================
    add_chapter_heading(doc, 9, "Roadmap, Cleanup and Handover Verification")

    add_section_heading(doc, "9.1", "Stale and Abandoned Code Cleanup Plan")
    doc.add_paragraph(
        "[OWNER] Several files in the repository represent abandoned prototypes or legacy code from other instruments. "
        "The successor should execute the following cleanup:"
    )
    cleanup_actions = [
        ("interfaces.py", "Empty file (0 bytes). Delete file or populate with SensorWorkerProtocol definitions."),
        ("gui_execution.py & gui_method_builder.py", "8-line placeholder stubs. [OWNER: Abandoned]. Safe to delete or move to an experimental branch."),
        ("test_engine.py", "274-line unreferenced exit-condition engine. [OWNER: Abandoned]. Safe to archive in execution/scratch/."),
        ("stgobain_mtr_rpi_main.c", "918-line firmware from an external client project. Remove from creep repository root."),
        ("reference_i2c.c", "836-line standalone experimental script with obsolete PA7 kill switch. Archive or delete."),
        ("servo_demo/ (entire folder)", "Isolated demo for servo tuning. Move to a separate utility repository."),
        ("agents.md", "Contains legacy references to NI-DAQmx and biaxial rigs. Replace with Creep architecture summary."),
    ]
    add_def_table(doc, cleanup_actions)

    add_section_heading(doc, "9.2", "Immediate 30 / 60 / 90 Day Successor Roadmap")
    doc.add_paragraph(
        "Recommended engineering objectives for the incoming custodian:"
    )
    roadmap_items = [
        ("Immediate (First 30 Days)",
         "1. Re-flash firmware from clean STM32CubeIDE build to confirm toolchain reproducibility.\n"
         "2. Migrate current_test_session.json path from dirname(__file__) to APPDATA/Insitumicron Creep GUI/.\n"
         "3. Reconcile build.spec to remove unused nidaqmx, PySpin, and OpenCV hooks, reducing installer size.\n"
         "4. Perform a 24-hour baseline test on a dummy specimen to verify continuous recording stability."),
        ("Medium-Term (60 Days)",
         "1. Implement EXTI external interrupt on PB4 for microsecond E-stop response.\n"
         "2. Enable STM32 Independent Watchdog (IWDG) with a 500 ms window to guard against firmware lockup.\n"
         "3. Clean up abandoned placeholder modules (gui_method_builder.py, test_engine.py)."),
        ("Long-Term (90 Days)",
         "1. Introduce dual-speed homing: fast approach (3.0 mm/s) followed by slow touch-off (0.2 mm/s).\n"
         "2. Add Modbus CRC telemetry error counter in GUI diagnostics panel.\n"
         "3. Implement automated cloud or NAS backup sync for completed Excel test workbooks."),
    ]
    for period, tasks in roadmap_items:
        add_sub_heading(doc, period)
        doc.add_paragraph(tasks)

    add_section_heading(doc, "9.3", "Handover Cold-Read Verification Protocol")
    doc.add_paragraph(
        "To validate this handover, the successor should execute the following cold-read test on a clean workstation:"
    )
    verify_steps = [
        ("Step 1: Clean Environment Setup", "Clone repository onto a clean Windows 11 machine without pre-existing Python paths."),
        ("Step 2: Python Dependency Install", "Create virtual environment (Python 3.10 or 3.11). Run: pip install -r requirements.txt. Confirm pyqtgraph, PySide6, numpy, openpyxl, reportlab install without errors."),
        ("Step 3: Firmware Compilation", "Open STM32CubeIDE. Import Creep_lc_ds project from 'firmware files.zip'. Execute Build All. Confirm 0 errors and 0 warnings."),
        ("Step 4: Execute Test Suite", "Run python tests/run_all_tests.py. Confirm all 8 test suites pass (Virtual STM32, Crash Recovery, Fault Injection, Soak Benchmark)."),
        ("Step 5: Sign-off Execution", "Execute a mock test run with virtual STM32 and sign off the handover verification block below."),
    ]
    add_def_table(doc, verify_steps)

    add_section_heading(doc, "9.4", "Handover Sign-off Block")
    signoff_rows = [
        ["Aravind", "Author / Embedded Systems Engineer", "2026-10-23", "Verified & Released", "Full system documentation delivered."],
        ["Engineering Team", "Incoming Custodian / Reviewer", "Pending", "Pending Review", "Cold-read verification pending."],
    ]
    add_header_table(doc, ["Name", "Role / Designation", "Date", "Status", "Remarks"], signoff_rows,
                     col_widths=[Inches(1.2), Inches(1.8), Inches(1.0), Inches(1.2), Inches(1.07)])

    # =========================================================================
    # CHAPTER 10: QUICK REFERENCE CARD
    # =========================================================================
    add_chapter_heading(doc, 10, "Quick Reference Card")

    add_section_heading(doc, "10.1", "Pin Map Quick Reference")
    ref_pins = [
        ["USART1 TX", "PA9", "Modbus TX to Leadshine Drive", "115200 baud, 8N2"],
        ["USART1 RX", "PA10", "Modbus RX (DMA2_Stream2_Ch4)", "Encoder feedback"],
        ["USART2 TX", "PA2", "USB-VCP Telemetry to PC", "115200 baud, 8N1"],
        ["USART2 RX", "PA3", "USB-VCP Commands from PC", "115200 baud, 8N1"],
        ["USART3 TX", "PC10", "Micro-Epsilon LVDT Poll TX", "256000 baud, 9-bit Even"],
        ["USART3 RX", "PC11", "Micro-Epsilon LVDT Data RX", "256000 baud, 9-bit Even"],
        ["I2C2 SCL", "PB10", "Load Cell Clock Line", "100 kHz Standard Mode"],
        ["I2C2 SDA", "PB3", "Load Cell Data Line", "7-bit Address 0x17"],
        ["Kill Switch", "PB4", "Emergency Kill Switch Input", "Active LOW, Pull-up"],
    ]
    add_header_table(doc, ["Signal", "MCU Pin", "Function / Peripheral", "Electrical Standard"], ref_pins,
                     col_widths=[Inches(1.2), Inches(0.8), Inches(2.5), Inches(1.77)])

    add_section_heading(doc, "10.2", "Command Protocol Quick Reference")
    ref_cmds = [
        ["START:<rpm>", "Set velocity (-1500 to +1500 RPM) and start motor."],
        ["START", "Start motor using current velocity setting."],
        ["STOP", "Immediately halt motor motion."],
        ["VEL:<rpm>", "Set target velocity without starting motor."],
        ["VELSET:<rpm>", "Live velocity update while motor is running."],
        ["ACC:<val>", "Set acceleration ramp (range 0 to 3000)."],
        ["DEC:<val>", "Set deceleration ramp (range 0 to 3000)."],
    ]
    add_def_table(doc, ref_cmds)

    add_section_heading(doc, "10.3", "Conversion Formulas Quick Reference")
    ref_convs = [
        ["Encoder Pulses -> mm", "disp_mm = (pulses / 10000.0) * 2.0"],
        ["Encoder Pulses -> cm", "disp_cm = (pulses / 10000.0) * 0.2"],
        ["Crosshead Speed -> RPM", "RPM = int(round(speed_mm_sec * 30.0))"],
        ["Load kg -> Newtons", "load_N = load_kg * 9.81f"],
        ["Sampling Interval (s)", "interval_s = 3600.0 / sampling_rate"],
    ]
    add_def_table(doc, ref_convs)

    # Save document
    os.makedirs(os.path.dirname(output_docx_path), exist_ok=True)
    doc.save(output_docx_path)
    print(f"SUCCESS: Saved Master Handover Document to {output_docx_path}")


if __name__ == "__main__":
    output_docx = os.path.abspath(r"docs/handover/InsituMicron_Creep_Master_Technical_Handover_Manual_V1.0.docx")
    bom_file = os.path.abspath(r"Creep Test IIT BHU BOM Electricals.xlsx")
    build_creep_master_manual(output_docx, bom_file)
