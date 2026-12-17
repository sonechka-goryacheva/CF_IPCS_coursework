"""Проверка интерактивного VPI через псевдотерминал Linux. Запуск из корня проекта."""
import os, pty, select, subprocess, re, time

def demo(kind, keys, expected):
    master, child = pty.openpty()
    sim = subprocess.Popen(['vvp', '-M', 'vpi', '-mkbd', f'sim/play_{kind}.vvp'],
                           stdin=child, stdout=child, stderr=child)
    os.close(child)
    capture = ''
    def wait_for(needle):
        nonlocal capture
        end = time.monotonic() + 15
        while needle not in capture and time.monotonic() < end:
            if select.select([master], [], [], 0.1)[0]:
                try:
                    capture += os.read(master, 8192).decode('utf-8', 'replace')
                except OSError:
                    break
        if needle not in capture:
            raise RuntimeError(f'{needle} не найдено\n{capture[-650:]}')
    try:
        wait_for('SEG = 0x')
        for k in keys:
            os.write(master, k.encode())
            time.sleep(.09)
        wait_for('SEG = 0x' + expected[:4].upper())
        os.write(master, b'q')
        wait_for('FINAL seg=' + expected)
        if sim.wait(timeout=10):
            raise RuntimeError('vvp завершился с ошибкой')
        print(kind, keys, 'PASS', re.findall(r'FINAL seg=\w+ led=\w+', capture)[-1])
    finally:
        if sim.poll() is None:
            sim.terminate()
            sim.wait()
        os.close(master)

if __name__ == '__main__':
    demo('calc', '12+30=', 'ff42 led=0000')
    demo('calc', '7-10=', 'ffa3 led=0000')
    demo('calc', '9/0=', 'fffe led=0000')
    demo('calc', '9/0=c10/3=', 'fff3 led=0000')
    demo('vending', '55', 'fff3 led=0003')
    demo('vending', '52', 'fff0 led=0001')
    demo('vending', '5c', 'fff5 led=0002')
