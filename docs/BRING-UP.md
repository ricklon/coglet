# Bring-up guide: from powered board to a calibrated robot

This is the order to work in, what "good" looks like at each step, and what to
check when it isn't. It links to the detailed docs instead of repeating them:
[ASSEMBLY.md](ASSEMBLY.md) (building), [CALIBRATION.md](CALIBRATION.md)
(endpoints), [OPERATION.md](OPERATION.md) (every command),
[AGENT-HUB.md](AGENT-HUB.md) (the hub) and [QUALIFICATION.md](QUALIFICATION.md)
(the checklist you record against).

Nothing here is a qualification result. A step is only "done" when someone
watched it, and you record that in QUALIFICATION.md.

## Ground rules

- **Servo rail off until a step says otherwise.** Audio, Wi-Fi, hub and the I²C
  checks all work without servo power, and a brownout from servo current can
  reset the board and drop the USB port.
- **Open the serial port with the servo rail off.** Opening a port can reset
  the board.
- **Wire by pad, never by GPIO.** Every board uses the same pads, so the
  wiring is the same on the C3, C6 and S3. See the
  [pad map](../hardware/WIRING.md#pad-map-every-board).
- **Power off to change a wire.** Don't rewire a live board.
- **Every boot starts released.** Nothing moves until you calibrate or engage.
- **Console commands start with `!`** (`!coglet scan`, not `coglet scan`).
  Every command is also an MCP tool, so the same steps work once the robot is
  on a hub.

Connect to the console with the Web Programmer's console page, `just monitor`,
or any terminal at 115200.

## The order of work

Do these in order. Don't start a step until the one before it checks out,
because the symptoms of an early fault look like later ones.

| # | Step | Command | Good looks like |
|---|---|---|---|
| 1 | Flash and boot | `!status` | Firmware version and board name |
| 2 | Wi-Fi | `!wifi SSID PASSWORD`, `!status` | An IP address |
| 3 | Servo board on the bus | `!coglet scan`, `!coglet state` | `0x40` listed, `"pca_initialized": true` |
| 4 | Speaker | `!speaker test` | A clean chime, no hiss |
| 5 | Microphone | `!mic status` while talking | A peak well above zero |
| 6 | Hub | `!server URL`, then `!status` | The robot shows on the hub's dashboard |
| 7 | Calibrate, one servo at a time | see below | `confirmed: true` for each fitted role |
| 8 | Whole-robot checks | `!coglet test`, then `engage` | Nothing moves until commanded |

Steps 1 to 5 are qualification stages 1 to 3. See
[ASSEMBLY.md §5](ASSEMBLY.md#5-first-power-up-no-servos).

## 2. Wi-Fi

```
!wifi SSID PASSWORD
!status
```

`!wifi` splits at the last space, so an SSID can contain spaces but a password
can't. The robot saves the network for the next connect. Reboot to apply it.

**`Wi-Fi disconnected, reason 201`** is ESP-IDF's "no AP found": the scan
didn't see that SSID. It isn't a wrong-password error. Check:

1. The saved SSID matches exactly, including case and trailing spaces
   (`!wifi list`).
2. The network is **2.4 GHz**. The ESP32 radios can't see 5 GHz.
3. The robot is in range, and its antenna is attached.
4. The router isn't on a channel the board skips (12 to 14) or hiding the SSID.
5. A phone hotspot isn't forcing 5 GHz.

## 3. The servo board (PCA9685)

```
!coglet scan        # expect 0x40 (and usually 0x70, the all-call address)
!coglet state       # expect "pca_initialized": true
```

The firmware sets the servo board up once, at boot. If it isn't answering then,
`pca_initialized` stays false and **every servo command fails with "invalid
state"**, including `release` and `calibrate`. That is a wiring or power
problem, not a mode problem.

| What you see | Likely cause |
|---|---|
| `pca_initialized: false`, `release` and `calibrate` both say invalid state | The board never initialised. Work through the rows below |
| No devices listed | SDA and SCL swapped (SDA is **D4**, SCL is **D5**; this was the cause in the first reported bring-up), no 3.3 V on the board's VCC, no common ground, or a cold joint |
| `0x41` to `0x7F` but not `0x40` | An address jumper is closed. All open gives `0x40` |
| `0x20`, `0x22` or other low addresses only | Not a PCA9685, which only lives at `0x40` to `0x7F`. Another I²C part is on those pads, or the "servo board" is something else. Check the chip marking |

To test a suspected SDA/SCL swap without rewiring: `!coglet scan 6 5` (S3 GPIO
numbers, reversed). It tears the servo bus down, so **reboot afterwards**.

**Fixing it needs a restart.** After any wiring change, power off, fix the
wire, power on. After a software-only change (a retried scan), `!reboot` is
enough, and it comes back released. Then check `0x40` and `pca_initialized`
again.

**/OE** (D10 on the S3). A missing pull-up doesn't stop `0x40` from showing up.
It only decides what the outputs do while the board resets: with no pull-up the
pin floats, and servos can twitch for a moment. The fix is the pull-up in
[ASSEMBLY.md §2](ASSEMBLY.md#2-prepare-the-boards). Do it before servo power
goes on.

## 4. Speaker

```
!speaker test
```

Wiring: [pad map](../hardware/WIRING.md#pad-map-every-board) and the
[diagram](ASSEMBLY.md#3-wire-the-logic-harness).

| What you hear | Likely cause |
|---|---|
| Steady hiss, or a pulsing sound | The amp has no word-select clock. **D2 must carry both amp LRC and mic WS**; D3 carries mic SD only. LRC and WS on D3 is the swapped layout |
| Silence | The amp's SD pin was grounded (leave SD unconnected), Vin has no 5 V, GND isn't common, a joint is cold, or the firmware was built for the other D2/D3 order. Fix the wires, don't flash to match them |
| Hiss, more with higher volume | GAIN floating or on GND. Tie GAIN to the amp's own Vin. This was the cause of the hiss in the first reported bring-up. See [What GAIN does](ASSEMBLY.md#what-gain-does) |
| Crackle that follows servo or camera activity | Power noise: share the servo rail with the amp's 5 V, long I²S wires beside servo wires, or no decoupling. Add 100 to 470 µF and 0.1 µF across the amp's Vin and GND |

Both the speaker pair and the I²C pair are easy to swap. The old C3 bench robot
was wired the other way round on both. See the note in
[WIRING.md](../hardware/WIRING.md#pad-map-every-board).

## 5. Microphone

```
!mic status       # while talking
```

A peak of zero means wiring: mic SD on D3, WS on D2, L/R tied to GND, and the
**external INMP441**, not the Sense board's PDM mic.

## 6. The hub

```
!server https://HUB_HOSTNAME/xiaozhi/ota/
!status
```

Use the full URL. A bare host makes the firmware use plain `http` on port 8003,
which is for a hub on the same network. A hub that requires enrollment takes
`?enrollment_token=TOKEN` on the URL, and you supply it privately: never in the
repo, a commit or a public firmware build. `!server` saves the URL and reboots.
Troubleshooting: [AGENT-HUB.md](AGENT-HUB.md#troubleshooting).

## 7. Calibration

Servo power on, **one servo fitted**, a hand on the power switch, and the voice
side quiet (calibration mode does that for you). Work bottom-up, one role at a
time, in this order: `base`, `neck_tilt`, `neck_roll`, `eye_pan`, `eye_tilt`,
`lids`, `jaw`, `ear_left`, `ear_right`.

```
!coglet calibrate           # outputs on, nothing moves
!coglet identify 0          # the servo you fitted must be the one that twitches
!coglet release             # the channel mapping is edited while released
!coglet fit base            # standard channel, 90/90 window
!coglet calibrate
!coglet explore base        # centre at 1500 us
!coglet nudge -2            # up to 5 degrees a step, stop SHORT of binding
!coglet mark low
!coglet nudge 2
!coglet mark high
!coglet confirm base        # a person watched both ends
!coglet save
```

Check it, then move to the next servo:

```
!coglet servo base 90
!coglet jog base 5
!coglet test base
!coglet state               # confirmed: true, low and high as marked
```

- **Mark by what the mechanism does, not by the number.** Endpoints are
  semantic (left, right, up, down, open, closed) and the numbers may run
  backwards.
- **Stop short of binding.** A humming servo is binding. Back off.
- **Positions are commands, not measurements.** `state` reports what was last
  commanded.
- **`mark` clears `confirmed`**, so a moved endpoint must be watched again.
- **Back up before any erase:** `!coglet export`. See
  [Backing up](CALIBRATION.md#backing-up).
- Full details, including the role table and `lid_coupling`:
  [CALIBRATION.md](CALIBRATION.md).

| Error | Meaning |
|---|---|
| Invalid state on **every** command, `pca_initialized: false` | The servo board never came up. See [section 3](#3-the-servo-board-pca9685) |
| Invalid state on `calibrate` only | The robot isn't released. `!coglet release`, then `calibrate` |
| Invalid state on `identify`, `explore`, `nudge`, `mark`, `jog`, `test` | Not in calibration mode. `!coglet calibrate` |
| Invalid state on `fit` | It only works while released. `release`, `fit`, then `calibrate` |
| Invalid argument | A role name that isn't exact, an extra word, a channel outside 0 to 15, `mark` with something other than `low` or `high`, or a step over 5 degrees |
| `ESP_ERR_NOT_SUPPORTED` on `gaze` or `blink` | The eye axes or the lid servo aren't fitted yet. Expected while building bottom-up |

## 8. Whole robot

When the servos you plan to fit are calibrated and confirmed:

```
!coglet test                # sweeps each calibrated role, base upward
!coglet release
!coglet engage              # needs at least one role fitted, every assigned role confirmed
!quiet off                  # calibration mode quieted the voice
```

Nothing should move until a command arrives. Watch for binding, collisions and
supply droop, and keep a hand on the switch. Then the coordinated-motion and
hub stages in [QUALIFICATION.md](QUALIFICATION.md).

## USB and power

- **The serial port doesn't appear** when the board is powered from a USB PD
  trigger board and then plugged into a laptop. Two supplies can be feeding one
  5 V rail, and a charge-only cable carries no data. Check first that the
  trigger is fixed at **5 V**: 9, 12 or 20 V on the 5V pad can destroy the
  XIAO. Then plug the laptop in alone with a known data cable, confirm the port,
  and add the other supply afterwards. Holding BOOT while plugging in forces
  the bootloader port, which separates a USB problem from a firmware one.
- **Servos have their own switched supply** with a common ground. Don't power
  them from the XIAO or from USB.

## Lessons learned

These come from one builder's first bring-up of an S3 robot: a noisy speaker,
then no sound, then a pulsing sound, then "invalid state" on every servo
command. The builder reported that the servo board problem was the **I²C wires
swapped** (SDA and SCL), and that `0x40` appeared once they were corrected. The
speaker hiss was the amp's **GAIN pin not connected to Vin**, and tying it to
Vin fixed it. The other audio causes below (the D2/D3 pair, power noise) are
the likely ones from the code and the wiring docs, and the builder hasn't
confirmed them. This is a builder's report, not a
qualification result, and the S3 pad map is still unchecked on hardware.

1. **Do the steps in order.** An early fault imitates a later one. "Invalid
   state" on `release` and `calibrate` looked like a calibration problem, but it
   was the servo board never coming up. Check `0x40` and `pca_initialized`
   before you touch calibration.
2. **A layout carried over from the old C3 bench robot has two swapped pairs,
   not one.** D2/D3 (word-select and mic data) and D4/D5 (SDA and SCL) were both
   the other way round. Swapping the I²C pair was what brought `0x40` up. Check
   all four pads together.
3. **Know the starting state before you swap anything.** Swapping a pair
   without checking where the wires started moved a working layout to a broken
   one, and gave silence and then pulsing. Write down what is on each pad, change
   one thing, and test.
4. **Sound is a poor guide to the cause.** The same wrong wire gave hiss,
   silence or pulsing. Trust the pad map, not the description of the noise.
5. **A floating pin is a fault.** The amp's GAIN pin left unconnected gives a
   higher, less stable gain and more noise. It was the cause of the speaker
   hiss: tying GAIN to the amp's own Vin fixed it. Check it before chasing
   power noise.
6. **"Invalid state" on everything means no servo board.** If both `release` and
   `calibrate` fail the same way, read `pca_initialized` in `!coglet state`.
   Then check SDA on D4 and SCL on D5 first: that was the cause.
7. **The addresses a scan finds tell you what is wrong.** `0x40` and `0x70` is
   a healthy PCA9685. Another address from `0x41` up is a closed address jumper.
   Addresses like `0x20` are some other part, because a PCA9685 never sits
   there.
8. **A wiring fix needs a restart.** The firmware sets up the servo board once,
   at boot. Power off to change a wire, then power on.
9. **A missing /OE pull-up is a servo-twitch risk, not a bus fault.** Fit it
   before servo power goes on, but don't expect it to fix a missing `0x40`.
10. **"Reason 201" means "no AP found".** Check the SSID, then 2.4 GHz, then
    range. It is not a password error.
11. **Check the supply before plugging in the laptop.** A USB PD trigger board
    must be fixed at 5 V, and a missing serial port is often a charge-only
    cable or two supplies on one rail.
12. **Keep the servo rail off while debugging logic.** It removes a whole class
    of brownout resets and surprise motion.

If you find a cause that is not here, add it, with how you confirmed it.
