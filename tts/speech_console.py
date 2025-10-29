import threading
import speech_recognition as sr

# Flag to keep running
running = True

def listen_for_speech():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    print("🎤 Voice listener started. Speak anytime!")

    while running:
        try:
            with mic as source:
                recognizer.adjust_for_ambient_noise(source)
                audio = recognizer.listen(source, phrase_time_limit=5)
            text = recognizer.recognize_google(audio)
            print(f"[Voice] You said: {text}")
        except sr.UnknownValueError:
            pass
        except sr.RequestError:
            print("❌ Could not connect to speech recognition service.")

def text_input():
    global running
    while running:
        cmd = input("[Text] Type something (or 'exit' to quit): ")
        if cmd.lower() == "exit":
            running = False
            print("🛑 Stopping all inputs...")

# Run speech and text input in parallel
speech_thread = threading.Thread(target=listen_for_speech, daemon=True)
speech_thread.start()

text_input()  # main thread handles user typing
