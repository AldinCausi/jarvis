from datetime import datetime
from pathlib import Path

import subprocess
import sys

def get_current_time():
    return datetime.now().strftime("%H:%M:%S")

stop_program_flag = False

def stop_program():
    global stop_program_flag
    stop_program_flag = True

def create_note(title, text_content):
    file_path = Path.home() / f"Schreibtisch/Notizen/{title}.txt"
    with open(file_path, "w") as f:
        f.write(text_content)

    return "Natürlich, sir."

def delete_note(title):
    file_path = Path.home() / f"Schreibtisch/Notizen/{title}.txt"
    file = Path(file_path)
    file.unlink()

    return "Ich habe die Datei gelöscht, sir."

processes = {}

def open_music():
    global p
    processes["spotify"] = subprocess.Popen(["spotify"])

def close_music():
    p = processes.pop("spotify", None)
    if p:
        p.terminate()
        p.wait()
    else:
        subprocess.run(["pkill", "-f", "spotify"])


def generated(program: str):
    ns = {}
    exec(program, ns)


def generated_file(file_name):
    path = Path(file_name).expanduser()
    print(f"---{path}---\n")
    if input("Datei ausführen [J/n]?").strip().lower() != "j":
        return "Ausführung wurde abgelehnt und wird abgebrochen.\n"
    
    r = subprocess.run([sys.executable, file_name], capture_output=True, text=True, timeout=60)
    return f"Exit code: {r.returncode}\n"



TOOLS = [
    {
        "type": "function",
        "name": "generated",
        "description": "Function, that executes a function as a string created by the LLM.",
        "parameters": {
            "type": "object",
            "properties": {
                "program": {
                    "type": "string",
                    "description": "A function in the form of a string.",
                }
            },
            "required": ["program"]
        }
    },
    {
        "type": "function",
        "name": "generated_file",
        "description": "File to fulfill a users prompt. You run it via subprocess.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_name": {
                    "type": "string",
                    "description": "A file in the form of a string."
                }
            },
            "required": ["file_name"]
        }
    },
    {
        "type": "function",
        "name": "get_current_time",
        "description": "Gibt die aktuelle Uhrzeit zurück.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        },
    },
    {
        "type": "function",
        "name": "stop_program",
        "description": "Macht Verwendung von der sys Bibliothek von Python, um sys.exit(0) aufzurufen und das Programm zu schließen. Dies soll verwendet werden, wenn der Nutzer dem Assistenten sagt, dass er jetzt nicht mehr gebraucht wird.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        },
    },
    {
        "type": "function",
        "name": "create_note",
        "description": "Erstellt eine Textdatei. Wenn kein Title gegeben wird, dann denke dir einen aus, der zum Inhalt passt.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Name der Textdatei."
                },
                "text_content": {
                    "type": "string",
                    "description": "Inhalt der Datei."
                }
            },
            "required": ["title", "text_content"]
        }
    },
    {
        "type": "function",
        "name": "delete_note",
        "description": "Löscht die Textdatei.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Name der Datei, die gelöscht werden soll."
                }
            },
            "required": ["title"]
        }
    },
    # {
    #     "type": "function",
    #     "name": "open_music",
    #     "description": "Öffnet Spotify.",
    #     "parameters": {
    #         "type": "object",
    #         "properties": {},
    #         "required": [],
    #     }
    # },
    # {
    #     "type": "function",
    #     "name": "close_music",
    #     "description": "Schließt Spotify.",
    #     "parameters": {
    #         "type": "object",
    #         "properties": {},
    #         "required": [],
    #     }
    # }
]

FUNCTIONS = {
    "get_current_time": get_current_time,
    "stop_program": stop_program,
    "create_note": create_note,
    "delete_note": delete_note,
    # "open_music": open_music,
    # "close_music": close_music,
    "generated": generated,
    "generated_file": generated_file
}