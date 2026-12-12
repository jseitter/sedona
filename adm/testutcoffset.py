#! /usr/bin/env python3
#
# Copyright (c) 2026 Joerg Seitter
# Licensed under the Academic Free License version 3.0
#
# Checks DateTimeServiceStd.doGetUtcOffset (datetimeStd/native/std): it is
# compiled with a small driver and run under several time zones, and its
# offset is compared with what the C library says for the same moment.
# Europe/Berlin and Australia/Sydney have daylight saving in opposite
# halves of the year, so one of them is in standard time whenever this
# runs: an offset that adds daylight saving because the zone merely has
# it fails in every season.
#
#   python3 adm/testutcoffset.py [cc]
#
# Unix only; needs the time zone database (/usr/share/zoneinfo).
#
import os, subprocess, sys, tempfile

ZONES = ["UTC", "Europe/Berlin", "Australia/Sydney", "America/New_York", "Asia/Kolkata"]

# The native needs only Cell and SedonaVM of the VM's header; the real one
# needs a platform's definitions, so the test gives it this one.
HEADER = r"""
#include <stdint.h>
#include <stddef.h>
typedef union { int32_t ival; float fval; void* aval; } Cell;
typedef struct SedonaVM_s SedonaVM;
"""

DRIVER = r"""
#include "sedona.h"
#include <stdio.h>
#include <time.h>
Cell datetimeStd_DateTimeServiceStd_doGetUtcOffset(SedonaVM* vm, Cell* params);
int main(void)
{
  time_t now = time(NULL);
  struct tm t;
  localtime_r(&now, &t);
  printf("%d %ld %d\n", datetimeStd_DateTimeServiceStd_doGetUtcOffset(NULL, NULL).ival,
         (long)t.tm_gmtoff, t.tm_isdst);
  return 0;
}
"""


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cc = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CC", "cc")
    native = os.path.join(root, "src", "kits", "datetimeStd", "native", "std")
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        driver = os.path.join(tmp, "driver.c")
        with open(driver, "w") as f:
            f.write(DRIVER)
        with open(os.path.join(tmp, "sedona.h"), "w") as f:
            f.write(HEADER)
        exe = os.path.join(tmp, "utcoffset")
        subprocess.run([cc, "-o", exe, "-I", tmp, "-I", native,
                        driver, os.path.join(native, "datetimeStd_DateTimeServiceStd.c")], check=True)
        seen_standard = seen_summer = False
        for zone in ZONES:
            if zone != "UTC" and not os.path.exists("/usr/share/zoneinfo/" + zone):
                print("FAIL %s: not in /usr/share/zoneinfo" % zone)
                failed += 1
                continue
            out = subprocess.run([exe], env=dict(os.environ, TZ=zone), check=True,
                                 capture_output=True, text=True).stdout.split()
            got, want, dst = int(out[0]), int(out[1]), int(out[2])
            if zone in ("Europe/Berlin", "Australia/Sydney"):
                seen_standard |= dst == 0
                seen_summer |= dst > 0
            if got == want:
                print("ok   %s: %+d s%s" % (zone, got, ", daylight saving" if dst > 0 else ""))
            else:
                print("FAIL %s: doGetUtcOffset says %+d s, the C library %+d s" % (zone, got, want))
                failed += 1
        if not (seen_standard and seen_summer):
            print("FAIL Berlin and Sydney were not one in standard time and one in daylight saving")
            failed += 1
    print("utc offset: %s" % ("all checks passed" if failed == 0 else "%d failed" % failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
