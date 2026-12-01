#! /usr/bin/env python3
#
# Copyright (c) 2026 Joerg Seitter
# Licensed under the Academic Free License version 3.0
#
# Checks the environment variable SEDONA_BIND_ADDRESS of the inet natives
# on a built VM: an app with a Sox service is started three times, and it
# is looked at from outside which local addresses its UDP port is bound to.
#
#   python3 adm/testbindaddress.py bin/svm scode/platUnix64.scode apps/platUnix.sab
#
# Unix only. The port of the app's Sox service (1876) has to be free.
#
import os, socket, subprocess, sys, tempfile, time

PORT = 1876


def other_address():
    """An IPv4 address of this machine that is not the loopback, or None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # nothing is sent
        address = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return None if address.startswith("127.") else address


def taken(address):
    """Whether the UDP port is in use on that address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind((address, PORT))
        return False
    except OSError:
        return True
    finally:
        s.close()


def run(svm, scode, app, setting, check):
    env = dict(os.environ)
    env.pop("SEDONA_BIND_ADDRESS", None)
    if setting is not None:
        env["SEDONA_BIND_ADDRESS"] = setting
    with tempfile.TemporaryDirectory() as work:
        log = open(os.path.join(work, "svm.log"), "w+")
        vm = subprocess.Popen([svm, scode, app], cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            # the service opens its port in the first cycles of the app
            end = time.time() + 15
            while time.time() < end and vm.poll() is None and not taken("127.0.0.1"):
                time.sleep(0.1)
            time.sleep(0.5)
            log.seek(0)
            return check(vm, log.read())
        finally:
            vm.kill()
            vm.wait()


def main():
    svm, scode, app = (os.path.abspath(a) for a in sys.argv[1:4])
    other = other_address()
    failed = []

    def expect(what, ok, output=""):
        print(("ok   " if ok else "FAIL ") + what)
        if not ok:
            failed.append(what)
            print(output)

    if taken("127.0.0.1"):
        sys.exit("port %d is in use on this machine; the check needs it" % PORT)
    if other is None:
        print("note this machine has no other address than the loopback: only half of the check is possible")

    def everywhere(vm, output):
        expect("not set: the port is bound on the loopback", taken("127.0.0.1"), output)
        if other:
            expect("not set: and on the machine's other address %s, as it always was" % other, taken(other), output)

    def loopback_only(vm, output):
        expect("127.0.0.1: the port is bound on the loopback", taken("127.0.0.1"), output)
        if other:
            expect("127.0.0.1: and not on the machine's other address %s" % other, not taken(other), output)

    def refused(vm, output):
        expect("not an address: the port is bound nowhere", not taken("127.0.0.1") and not (other and taken(other)), output)
        expect("not an address: and the VM says why", "SEDONA_BIND_ADDRESS is not an IP address: everywhere" in output, output)

    run(svm, scode, app, None, everywhere)
    run(svm, scode, app, "127.0.0.1", loopback_only)
    run(svm, scode, app, "everywhere", refused)

    if failed:
        sys.exit("%d checks failed" % len(failed))
    print("bind address: all checks passed")


if __name__ == "__main__":
    main()
