"""Battery levels that devices publish over Bluetooth's standard battery service (GATT 0x180F).

Many third-party keyboards, mice and headsets publish their level this way even when macOS's
own Bluetooth report shows none. Reading it needs Bluetooth permission, which macOS grants only
to an app that declares why it wants it. So the reading is done by a tiny native helper app,
"MacDeck Bluetooth", kept in MacDeck's settings folder: it has no window or Dock icon, reads the
levels, writes them to a file and quits.

The helper is compiled on this Mac from the Swift source below, the first time it's needed,
with the Swift compiler from Apple's Command Line Tools. Being native and living outside the
project folder, it needs no access to Desktop or Documents and doesn't depend on Python.
"""

from __future__ import annotations

import hashlib
import json
import plistlib
import subprocess
import time
from pathlib import Path

BUNDLE_ID = "dev.macdeck.bluetooth"
EXECUTABLE = "macdeck-bluetooth"
WHY = "MacDeck shows the battery level of your Bluetooth keyboard, mouse and headphones."

SWIFT_SOURCE = r"""
import CoreBluetooth
import Foundation

let batteryService = CBUUID(string: "180F")
let batteryLevel = CBUUID(string: "2A19")

final class Reader: NSObject, CBCentralManagerDelegate, CBPeripheralDelegate {
    var manager: CBCentralManager!
    var pending = Set<UUID>()
    var peripherals: [CBPeripheral] = []
    var levels: [String: Int] = [:]
    var problem: String? = nil
    var done = false

    override init() {
        super.init()
        manager = CBCentralManager(delegate: self, queue: nil)
    }

    func finish(_ peripheral: CBPeripheral) {
        pending.remove(peripheral.identifier)
        if pending.isEmpty { done = true }
    }

    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        switch central.state {
        case .poweredOn:
            let found = central.retrieveConnectedPeripherals(withServices: [batteryService])
            if found.isEmpty { done = true }
            for peripheral in found {
                peripherals.append(peripheral)
                pending.insert(peripheral.identifier)
                peripheral.delegate = self
                central.connect(peripheral, options: nil)
            }
        case .unauthorized:
            problem = "unauthorized"
            done = true
        case .poweredOff:
            problem = "off"
            done = true
        case .unsupported:
            problem = "unsupported"
            done = true
        default:
            break
        }
    }

    func centralManager(_ central: CBCentralManager, didConnect peripheral: CBPeripheral) {
        peripheral.discoverServices([batteryService])
    }

    func centralManager(_ central: CBCentralManager, didFailToConnect peripheral: CBPeripheral, error: Error?) {
        finish(peripheral)
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverServices error: Error?) {
        let services = (peripheral.services ?? []).filter { $0.uuid == batteryService }
        if services.isEmpty {
            finish(peripheral)
            return
        }
        for service in services {
            peripheral.discoverCharacteristics([batteryLevel], for: service)
        }
    }

    func peripheral(_ peripheral: CBPeripheral, didDiscoverCharacteristicsFor service: CBService, error: Error?) {
        let characteristics = (service.characteristics ?? []).filter { $0.uuid == batteryLevel }
        if characteristics.isEmpty {
            finish(peripheral)
            return
        }
        for characteristic in characteristics {
            peripheral.readValue(for: characteristic)
        }
    }

    func peripheral(_ peripheral: CBPeripheral, didUpdateValueFor characteristic: CBCharacteristic, error: Error?) {
        if let data = characteristic.value, let first = data.first {
            levels[peripheral.name ?? "Bluetooth device"] = min(100, Int(first))
        }
        finish(peripheral)
    }
}

var outPath: String? = nil
let arguments = CommandLine.arguments
if let index = arguments.firstIndex(of: "--out"), index + 1 < arguments.count {
    outPath = arguments[index + 1]
}

let reader = Reader()
let deadline = Date().addingTimeInterval(25)
while !reader.done && Date() < deadline {
    _ = RunLoop.current.run(mode: .default, before: Date().addingTimeInterval(0.2))
}
for peripheral in reader.peripherals {
    reader.manager.cancelPeripheralConnection(peripheral)  // only MacDeck's link; the Mac stays connected
}
if !reader.done && reader.levels.isEmpty && reader.problem == nil {
    reader.problem = "no answer from Bluetooth (allow MacDeck Bluetooth if macOS asked)"
}

var result: [String: Any] = [:]
result["devices"] = reader.levels.map { entry -> [String: Any] in ["name": entry.key, "percent": entry.value] }
if let problem = reader.problem {
    result["error"] = problem
} else {
    result["error"] = NSNull()
}
if let json = try? JSONSerialization.data(withJSONObject: result) {
    if let outPath = outPath {
        try? json.write(to: URL(fileURLWithPath: outPath))
    } else {
        FileHandle.standardOutput.write(json)
    }
}
"""

_cache: tuple[float, dict] = (0.0, {})


def info_plist() -> bytes:
    return plistlib.dumps(
        {
            "CFBundleIdentifier": BUNDLE_ID,
            "CFBundleName": "MacDeck Bluetooth",
            "CFBundleDisplayName": "MacDeck Bluetooth",
            "CFBundleExecutable": EXECUTABLE,
            "CFBundlePackageType": "APPL",
            "CFBundleVersion": "2",
            "LSUIElement": True,  # no Dock icon, no menu bar
            "NSBluetoothAlwaysUsageDescription": WHY,
        }
    )


def ensure_bundle(home: Path) -> Path:
    """Write the helper app and compile it if the source changed. Raises RuntimeError on failure."""
    bundle = home / "MacDeck Bluetooth.app"
    contents = bundle / "Contents"
    (contents / "MacOS").mkdir(parents=True, exist_ok=True)
    (contents / "Resources").mkdir(exist_ok=True)
    plist = contents / "Info.plist"
    if not plist.exists() or plist.read_bytes() != info_plist():
        plist.write_bytes(info_plist())

    binary = contents / "MacOS" / EXECUTABLE
    source = contents / "Resources" / "main.swift"
    stamp = contents / "Resources" / "source.sha1"
    digest = hashlib.sha1(SWIFT_SOURCE.encode()).hexdigest()
    built = binary.exists() and binary.read_bytes()[:4] in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe")
    if built and stamp.exists() and stamp.read_text() == digest:
        return bundle

    source.write_text(SWIFT_SOURCE)
    try:
        build = subprocess.run(
            ["xcrun", "swiftc", "-O", str(source), "-o", str(binary)], capture_output=True, text=True, timeout=180
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"build: {e}") from e
    if build.returncode != 0:
        detail = (build.stderr or build.stdout).strip().splitlines()
        raise RuntimeError("build: " + (" | ".join(detail[:6]) or f"swiftc exited with {build.returncode}"))
    # an ad-hoc signature lets macOS remember the Bluetooth permission
    subprocess.run(["codesign", "--force", "--sign", "-", str(bundle)], capture_output=True, check=False)
    stamp.write_text(digest)
    return bundle


def read(home: Path, max_age: float = 300, timeout: float = 40) -> dict:
    """{"devices": [{"name", "percent"}], "error": str | None}, kept for `max_age` seconds."""
    global _cache
    checked, result = _cache
    if result and time.time() - checked < max_age:
        return result
    out = home / "bluetooth-levels.json"
    if out.exists():
        out.unlink()
    try:
        bundle = ensure_bundle(home)
        subprocess.run(
            ["open", "-W", "-n", "-g", str(bundle), "--args", "--out", str(out)],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        result = (
            json.loads(out.read_text())
            if out.exists()
            else {"devices": [], "error": "the Bluetooth helper stopped without an answer"}
        )
    except RuntimeError as e:
        result = {"devices": [], "error": str(e)}
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        result = {"devices": [], "error": f"the Bluetooth helper didn't answer ({type(e).__name__})"}
    _cache = (time.time(), result)
    return result


def explain(error: str | None) -> str | None:
    if not error:
        return None
    if error == "unauthorized":
        return (
            "macOS hasn't allowed Bluetooth for MacDeck. Open System Settings > Privacy & Security > "
            "Bluetooth and turn on MacDeck Bluetooth."
        )
    if error == "off":
        return "Bluetooth is off."
    if error == "unsupported":
        return "This Mac doesn't support Bluetooth Low Energy."
    if error.startswith("build:"):
        if "xcrun" in error or "active developer" in error or "No such file" in error:
            return "The Swift compiler isn't installed. Run: xcode-select --install"
        return f"Couldn't build the Bluetooth helper ({error[6:].strip()})."
    return f"Couldn't read Bluetooth batteries: {error}."
