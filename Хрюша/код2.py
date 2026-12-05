import pyaudio
import struct
from threading import Thread
import tkinter as tk
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 50000
CHUNK = 5000
chunks = []

state = {
    "stop": False,
    "volume": 0,
    "status": "Ожидание звука...",
    'mode': 'wait'
}


def chunk_volume(data):
    values = struct.unpack(f"<{len(data) // 2}h", data)
    total = sum(abs(v) for v in values)
    return total // len(values) if values else 0


def make_faster_or_higher(values, n=2):
    return list(values[::n])


def record(seconds, audio, stream):
    chunks = []
    remaining = int(seconds * RATE)
    co = 0

    while remaining > 0 and not state["stop"]:
        data = stream.read(CHUNK, exception_on_overflow=False)
        s = chunk_volume(data)
        state["volume"] = s

        if s <= 600 and co < 15:
            co += 1
        elif s <= 600 and co == 15:
            break
        else:
            co = 0

        count = min(CHUNK, remaining)
        chunks.append(data)
        remaining -= count

    return b"".join(chunks)


def play(data, audio):
    stream = audio.open(
        format=FORMAT, channels=CHANNELS, rate=RATE, output=True
    )
    chunk_bytes = CHUNK * 2 * CHANNELS
    for start in range(0, len(data), chunk_bytes):
        if state["stop"]:
            break
        stream.write(data[start : start + chunk_bytes])
    stream.stop_stream()
    stream.close()

def listen():
    audio = pyaudio.PyAudio()
    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK,
    )

    try:
        while not state["stop"]:
            state["status"] = "Ожидание звука (скажите что-нибудь)..."
            data = stream.read(CHUNK, exception_on_overflow=False)
            s = chunk_volume(data)
            state["volume"] = s
            state['mode'] = 'wait'

            if s >= 800:
                state["status"] = "Идет запись..."
                recording = data + record(9.9, audio, stream)
                state['mode'] = 'l'

                if state["stop"]:
                    break

                state["status"] = "говрою..."
                unpacked = struct.unpack(f"<{len(recording) // 2}h", recording)
                processed = make_faster_or_higher(unpacked, 2)
                packed = struct.pack(f"<{len(processed)}h", *processed)
                print(state)
                play(packed, audio)
    finally:
        stream.stop_stream()
        stream.close()
        audio.terminate()
        

def wait_for_worker():
    if worker.is_alive():
        window.after(50, wait_for_worker)
    else:
        window.destroy()
step = 1
def refresh():
    
    global step
    if state.get("mode") == "wait":
        label.configure(image=img_wait)
    elif state.get('mode') == 'l':
        if step == 1:
            label.configure(image=img_play1)
            step = 2
        elif step == 2:
            label.configure(image=img_play2)
            step = 3
        else:
            label.configure(image=img_play3)
            step = 1
    window.after(50, refresh)
def close_window():
    if state["stop"]:
        return
    state["stop"] = True
    label.configure(text="Завершаем запись...")
    wait_for_worker()


window = tk.Tk()
window.title("Уровень микрофона")
img_wait = tk.PhotoImage(file="слушаю.png")
img_play1 = tk.PhotoImage(file="говорю1.png")
img_play2 = tk.PhotoImage(file="говорю2.png")
img_play3 = tk.PhotoImage(file="говорю3.png")
label = tk.Label(window, image=img_wait)
label.pack()
window.protocol("WM_DELETE_WINDOW", close_window)

worker = Thread(target=listen)
worker.start()
refresh()
window.mainloop()
