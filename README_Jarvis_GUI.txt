J.A.R.V.I.S. DESKTOP HUD

WHAT THIS DOES
This is a separate desktop interface for your existing Jarvis assistant. It starts
jarvis.py as a background process and displays its status, recognized speech, and
spoken replies. It does not rewrite or replace your working voice/memory code.

INSTALL
1. Stop/close any currently running Jarvis terminal session first (avoid two copies using the microphone).
2. Put jarvis_gui.pyw and Start_Jarvis_GUI.bat in the SAME folder as jarvis.py.
3. Keep your existing Kokoro files in that folder too:
   - kokoro-v1.0.onnx
   - voices-v1.0.bin
4. Double-click Start_Jarvis_GUI.bat.

REQUIREMENTS
- Windows
- Python 3.13 installed with tkinter and the Python Launcher (pyw)
- Your existing Jarvis dependencies and Ollama/model already installed

USE
- Click START ASSISTANT. The GUI will launch your existing jarvis.py.
- Say "Jarvis" followed by your request.
- After a reply, you have the follow-up window already configured in jarvis.py.
- Say "dismissed" to put Jarvis to sleep.
- Say "Jarvis, goodbye" to make the assistant exit.
- STOP terminates the assistant process.
- CLEAR DISPLAY only clears the on-screen conversation; it does not erase memory.json.

NOTES
- The animated center core indicates software state; it is not a microphone-level meter.
- The GUI and jarvis.py need to stay together so the voice/model files are found.
- If the assistant fails to start, check the message stream in the GUI for the error.
