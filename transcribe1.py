from PyQt5.QtWidgets import (QWidget, QPushButton, QVBoxLayout, QLabel, QFileDialog, QProgressBar, QHBoxLayout, QFrame, QTextEdit)
from PyQt5.QtCore import Qt, QSize, QProcess
from PyQt5.QtGui import QPixmap, QIcon, QFont, QPalette, QBrush, QCursor
from PyQt5.QtWidgets import QApplication

import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from scipy.ndimage import median_filter
import sys
import os

import librosa
from mido import Message, MidiFile, MidiTrack
import mido
import numpy as np

from transcribe import AudioPlayer

import warnings
warnings.filterwarnings("ignore", category=UserWarning, module='matplotlib')

NOTE_NAME_TO_MIDI = {
    'C0': 12, 'C#0': 13, 'D0': 14, 'D#0': 15,
    'E0': 16, 'F0': 17, 'F#0': 18, 'G0': 19,
    'G#0': 20, 'A0': 21, 'A#0': 22, 'B0': 23,
    'C1': 24, 'C#1': 25, 'D1': 26, 'D#1': 27,
    'E1': 28, 'F1': 29, 'F#1': 30, 'G1': 31,
    'G#1': 32, 'A1': 33, 'A#1': 34, 'B1': 35,
    'C2': 36, 'C#2': 37, 'D2': 38, 'D#2': 39,
    'E2': 40, 'F2': 41, 'F#2': 42, 'G2': 43,
    'G#2': 44, 'A2': 45, 'A#2': 46, 'B2': 47,
    'C3': 48, 'C#3': 49, 'D3': 50, 'D#3': 51,
    'E3': 52, 'F3': 53, 'F#3': 54, 'G3': 55,
    'G#3': 56, 'A3': 57, 'A#3': 58, 'B3': 59,
    'C4': 60, 'C#4': 61, 'D4': 62, 'D#4': 63,
    'E4': 64, 'F4': 65, 'F#4': 66, 'G4': 67,
    'G#4': 68, 'A4': 69, 'A#4': 70, 'B4': 71,
    'C5': 72, 'C#5': 73, 'D5': 74, 'D#5': 75,
    'E5': 76, 'F5': 77, 'F#5': 78, 'G5': 79,
    'G#5': 80, 'A5': 81, 'A#5': 82, 'B5': 83,
    'C6': 84, 'C#6': 85, 'D6': 86, 'D#6': 87,
    'E6': 88, 'F6': 89, 'F#6': 90, 'G6': 91,
    'G#6': 92, 'A6': 93, 'A#6': 94, 'B6': 95,
    'C7': 96, 'C#7': 97, 'D7': 98, 'D#7': 99,
    'E7': 100, 'F7': 101, 'F#7': 102, 'G7': 103,
    'G#7': 104, 'A7': 105, 'A#7': 106, 'B7': 107,
    'C8': 108, 'C#8': 109, 'D8': 110, 'D#8': 111,
    'E8': 112, 'F8': 113, 'F#8': 114, 'G8': 115,
    'G#8': 116, 'A8': 117, 'A#8': 118, 'B8': 119
}
enharmonic_map = {
    'C♯': 'D♭',
    'D♯': 'E♭',
    'F♯': 'G♭',
    'G♯': 'A♭',
    'A♯': 'B♭'
}

class TranscriptionUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Transcription")
        self.setFixedSize(1920, 1080)

        # Background setup
        self.setAutoFillBackground(True)
        self.background = QLabel(self)
        palette = QPalette()
        background = QPixmap("C:/Users/DELL/Desktop/Signal Processing Project/QTWallpaper.jpg").scaled(self.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        palette.setBrush(QPalette.Background, QBrush(background))
        self.setPalette(palette)

        # Overlay darkening effect
        overlay = QFrame(self)
        overlay.setStyleSheet("""
            background-color: qlineargradient(spread:pad, x1:0, y1:1, x2:1, y2:0, 
            stop:0 rgba(0, 0, 0, 77), stop:1 rgba(6, 0, 15, 230));
        """)
        overlay.setGeometry(0, 0, 1920, 1080)

        layout = QVBoxLayout(self)

        # Buttons: Home on the left, Browse and Go on the right
        button_layout = QHBoxLayout()

        # Home button on the left
        home_button = QPushButton("  Home")
        home_button.setIcon(QIcon("C:/Users/DELL/Desktop/Signal Processing Project/icons/home.png"))
        home_button.setIconSize(QSize(30, 30))
        home_button.clicked.connect(self.open_main_py)
        home_button.setStyleSheet(self.get_button_style())
        home_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        button_layout.addWidget(home_button, alignment=Qt.AlignLeft)

        # Add stretch before the label to push it to the center
        button_layout.addStretch(1)

        # Text field (QLabel) for displaying file selection status
        self.file_status_label = QLabel("Select .wav file to process", self)
        self.file_status_label.setStyleSheet("color: white; font: 14pt 'Segoe UI';")
        self.file_status_label.setAlignment(Qt.AlignCenter)
        button_layout.addWidget(self.file_status_label, alignment=Qt.AlignCenter)

        # Add stretch after the label to keep it centered
        button_layout.addStretch(1)

        # Browse button on the right
        browse_button = QPushButton("  Browse WAV File")
        browse_button.setIcon(QIcon("C:/Users/DELL/Desktop/Signal Processing Project/icons/browse.png"))
        browse_button.setIconSize(QSize(30, 30))
        browse_button.clicked.connect(self.browse_wav_file)
        browse_button.setStyleSheet(self.get_button_style())
        browse_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        button_layout.addWidget(browse_button, alignment=Qt.AlignRight)

        # Go button on the right
        go_button = QPushButton("  Go  ")
        go_button.setIcon(QIcon("C:/Users/DELL/Desktop/Signal Processing Project/icons/go.png"))
        go_button.setIconSize(QSize(30, 30))
        go_button.setStyleSheet(self.get_button_style())
        go_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        go_button.clicked.connect(self.start_transcription)  # Connect this to the function that processes the WAV file
        button_layout.addWidget(go_button, alignment=Qt.AlignRight)

        layout.addLayout(button_layout)

        # Add spacing
        layout.addSpacing(5)

        # Progress bar
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid grey;
                border-radius: 5px;
                text-align: center;
                font-size: 14pt;
                color: white;
                background-color: #333;
            }
            QProgressBar::chunk {
                background-color: #8800FF;
                width: 20px;
            }
        """)
        layout.addWidget(self.progress_bar)

        # Add spacing
        layout.addSpacing(5)

        # Transcription Output Box
        self.transcription_box = QTextEdit(self)
        self.transcription_box.setReadOnly(True)
        self.transcription_box.setFixedHeight(350)
        self.transcription_box.setStyleSheet("""
            background-color: rgba(0, 0, 0, 0.5);
            color: white;
            font-size: 13pt;
            padding: 20px;
            border-radius: 10px;
            height: 300px;
        """)
        #self.transcription_box.setText("Transcribed notes will appear here.")
        layout.addWidget(self.transcription_box)

        # Add spacing
        layout.addSpacing(5)

        # Buttons for Generate MIDI and Write Output
        buttons_layout = QHBoxLayout()

        midi_button = QPushButton("Generate MIDI File")
        midi_button.setIconSize(QSize(40, 40))
        midi_button.setStyleSheet(self.get_button_style1())
        midi_button.clicked.connect(self.generate_midi)
        midi_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        buttons_layout.addWidget(midi_button)

        text_button = QPushButton("Write Output to .txt File")
        text_button.setIconSize(QSize(40, 40))
        text_button.setStyleSheet(self.get_button_style1())
        text_button.clicked.connect(self.generate_txt)
        text_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        buttons_layout.addWidget(text_button)

        layout.addLayout(buttons_layout)

        # Add spacing
        layout.addSpacing(5)
        # Waveform Display Box with Play/Pause Button
        waveform_layout = QHBoxLayout()
        '''waveform_box = QLabel(self)
            waveform_box.setStyleSheet("""
            background-color: rgba(0, 0, 0, 0.35);
            color: white;
            font-size: 13pt;
            padding: 20px;
            border-radius: 10px;
            min-height: 100px;
            min-width: 1720px;
        """)
        waveform_box.setText("Waveform will appear here.")'''

        self.play_button = QPushButton(self)
        self.play_button.setIcon(QIcon("C:/Users/DELL/Desktop/Signal Processing Project/icons/play.png"))
        self.play_button.setIconSize(QSize(65, 65))
        self.play_button.setFixedSize(120, 120)  # Maintain square shape
        self.play_button.setStyleSheet(self.get_button_style())
        self.play_button.setCursor(QCursor(Qt.PointingHandCursor))  # Set cursor to pointer
        self.play_button.clicked.connect(self.play_audio)

        # Add the button to the layout without stretching
        
        
        #bottom_layout = QVBoxLayout()
        #bottom_layout.addWidget(self.canvas)
        
        self.figure = plt.figure(figsize=(20, 2)) 
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("""
            background-color: qlineargradient(spread:pad, x1:0, y1:1, x2:1, y2:0, 
            stop:0 rgba(0, 0, 0, 77), stop:1 rgba(6, 0, 15, 230));
        """)
        #self.canvas.setStyleSheet("background:transparent;")
        layout.addLayout(waveform_layout)
        waveform_layout.addWidget(self.play_button, alignment=Qt.AlignLeft)  # Align to the left
        waveform_layout.addWidget(self.canvas)

        # Add spacing
        layout.addSpacing(5)

        # Live Note Display Box
        self.live_note_box = QTextEdit(self)
        self.live_note_box.setReadOnly(True)
        self.live_note_box.setStyleSheet("""
            background-color: rgba(0, 0, 0, 0.5);
            color: white;
            font-size: 13pt;
            padding: 10px;
            border-radius: 10px;
        """)
        self.live_note_box.setText("Live note being played will appear here.")
        layout.addWidget(self.live_note_box)

        self.setLayout(layout)

        self.wav_file = None
        self.notes = []
        self.transcription = ""
        self.y = None
        self.sr = None

    def browse_wav_file(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Select WAV file", "", "WAV Files (*.wav);;All Files (*)", options=options)
        if file_path:
            self.wav_file = file_path
            self.file_status_label.setText(f"Loaded: {file_path.split('/')[-1]}")

    def start_transcription(self):
        if self.wav_file:
            self.progress_bar.setValue(0)  # Reset progress bar
            self.transcribe_music(self.wav_file)

    def find_bpm(self, wav_file):
        y, sr = librosa.load(wav_file)
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        tempo, _ = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr)
        return round(tempo.item()) * 2

    def transcribe_notes(self, wav_file, bpm):
        y, sr = librosa.load(wav_file)
        self.y = y
        self.sr = sr
        # Apply Harmonic-Percussive Source Separation
        y_harmonic, y_percussive = librosa.effects.hpss(y)

        # Compute the onset frames for note detection
        onset_frames = librosa.onset.onset_detect(y=y_harmonic, sr=sr, units='frames')
        times = librosa.frames_to_time(onset_frames, sr=sr)

        # Compute pitches using Harmonic component only
        pitches, magnitudes = librosa.piptrack(y=y_harmonic, sr=sr)

        notes = []
        total_frames = len(onset_frames) - 1

        for i in range(total_frames):
            start_frame = onset_frames[i]
            end_frame = onset_frames[i + 1]

            # Analyze the segment corresponding to the detected onset
            mag_segment = magnitudes[:, start_frame:end_frame]
            pitch_segment = pitches[:, start_frame:end_frame]

            if mag_segment.size > 0:
                # Find the maximum magnitude and its corresponding pitch index
                max_indices = mag_segment.argmax(axis=0)

                for j in range(mag_segment.shape[1]):
                    if mag_segment[max_indices[j], j] > 0:  # Check if max magnitude is greater than zero
                        avg_pitch = pitch_segment[max_indices[j], j]
                        if avg_pitch > 0:
                            note = librosa.hz_to_note(avg_pitch)
                            duration = times[i + 1] - times[i]
                            notes.append([note, duration])
                            break  # Stop after finding the first valid pitch

                self.progress_bar.setValue(int((i / total_frames) * 100) + 8)  # Update progress bar

        ideal_note_duration = 60 / bpm

        newnotes = []
        for note in notes:
            if note[0][-1] == '5':
                newnotes.append([note[0][:-1]+'4', note[1]])
                continue
            newnotes.append(note)
        notes = newnotes

        self.notes = notes
        transcribed_notes = [[note[0], round(note[1] / ideal_note_duration)] for note in notes]

        str_notes = []
        for note in transcribed_notes:
            if note[1] == 0:
                continue
            str_notes += [note[0]] + [" - "] * (note[1] - 1)

        res = "\n"
        j = 1
        for i in range(0, len(str_notes), 4):
            res += " ".join(str_notes[i:i + 4]) + "| "
            if j%4==0:
                res+="\n"
            j+=1
        self.display_waveform(y, sr)
        self.trancription = res
        return res


    def transcribe_music(self, wav_file):
        bpm = self.find_bpm(wav_file)
        transcribed_notes = self.transcribe_notes(wav_file, bpm)
        self.update_output(transcribed_notes, bpm)

    def update_output(self, notes, bpm):
        self.transcription_box.append(f"Time Signature: 4/4\nBPM: {bpm}\n")
        self.transcription_box.append(notes)

    def update_live_transcription(self, progress):
        total_notes = len(self.notes)
        current_note_index = int(progress * total_notes)
        if current_note_index < total_notes:
            displayed_notes ="\t"*4 + self.notes[current_note_index][0]
            self.live_note_box.setText(f"<b style='font-size: 36px; text-align: center;'>{displayed_notes}</b>")
            self.display_waveform(self.y, self.sr)

    def generate_midi(self):
        notes = self.notes
        midi_file = MidiFile()
        track = MidiTrack()
        midi_file.tracks.append(track)

        # Define the initial time and velocity
        velocity = 64  # Standard velocity for MIDI

        # Loop through each note and duration in the input
        for note_info in notes:
            note_name = note_info[0]
            duration = float(note_info[1])  # Convert duration to float
            
            # Convert note name to MIDI note number
            midi_note = NOTE_NAME_TO_MIDI.get(note_name)
            if midi_note is None:
                print(f"Warning: '{note_name}' is not a valid note name.")
                continue  # Skip invalid notes

            # Ensure midi_note is an integer
            midi_note = int(midi_note)

            # Add a note on message
            track.append(Message('note_on', note=midi_note, velocity=velocity, time=0))
            
            # Calculate the duration in ticks (assuming a tempo of 120 BPM)
            ticks_per_beat = midi_file.ticks_per_beat
            beat_duration = 60 / 120  # 120 BPM
            ticks_per_second = ticks_per_beat / beat_duration
            duration_in_ticks = int(duration * ticks_per_second)

            # Ensure duration_in_ticks is an integer
            duration_in_ticks = int(duration_in_ticks)

            # Add a note off message after the duration
            track.append(Message('note_off', note=midi_note, velocity=velocity, time=duration_in_ticks))

        # Save the MIDI file
        midi_file_name = "output.mid"
        midi_file.save(midi_file_name)

        # Optionally, you can display a message or return the filename
        self.file_status_label.setText(f"MIDI file generated successfully.")
        print(f"MIDI file '{midi_file_name}' generated successfully.")

    def generate_txt(self):
        txt_file_path, _ = QFileDialog.getSaveFileName(self, "Save TXT file", "", "Text Files (*.txt);;All Files (*)")
        with open(txt_file_path, 'w') as f:
            f.write(f"Time Signature: 4/4\nBPM: {self.find_bpm(self.wav_file)}\n")
            f.write(self.transcription)
        self.file_status_label.setText("TXT file generated successfully!")

    def display_waveform(self, y, sr):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        librosa.display.waveshow(y, sr=sr, ax=ax)
        self.canvas.draw()

    def play_audio(self):
        if self.wav_file:
            self.audio_player = AudioPlayer(self.wav_file)
            self.audio_player.progress_signal.connect(self.update_live_transcription)
            self.audio_player.start()

    def open_main_py(self):
        process = QProcess(self)
        process.start("python", ["main.py"])
        self.close()

    def get_button_style(self):
        return """
            QPushButton {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0.296, x2:1, y2:0.704, 
                    stop:0 rgba(204, 0, 191, 151), stop:0.333333 rgba(138, 29, 224, 89), 
                    stop:0.680751 rgba(101, 44, 223, 82), stop:1 rgba(62, 62, 255, 163));
                    font: 800 14pt "Gotham";
                    padding: 10px 15px;
                    border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 20px;
                    color: rgba(255,255,255,0.8);
                    max-width: 550;  
                }
                QPushButton:hover {
                    border: 2px solid rgba(255, 254, 252, 105);
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, 
                    stop:0 rgba(188, 14, 173, 162), stop:0.403507 rgba(110, 23, 213, 111), 
                    stop:0.68284 rgba(99, 49,215, 77), stop:1 rgba(67, 67, 221, 170));
                }
        """

    def get_button_style1(self):
        return """
            QPushButton {
                    background-color: qlineargradient(spread:pad, x1:0, y1:0.296, x2:1, y2:0.704, 
                    stop:0 rgba(204, 0, 191, 151), stop:0.333333 rgba(138, 29, 224, 89), 
                    stop:0.680751 rgba(101, 44, 223, 82), stop:1 rgba(62, 62, 255, 163));
                    font: 800 14pt "Gotham";
                    padding: 15px 15px;
                    border: 1px solid rgba(255,255,255,0.1);
                    border-radius: 20px;
                    color: rgba(255,255,255,0.8);
                    max-width: 550;  
                }
                QPushButton:hover {
                    border: 2px solid rgba(255, 254, 252, 105);
                    background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, 
                    stop:0 rgba(188, 14, 173, 162), stop:0.403507 rgba(110, 23, 213, 111), 
                    stop:0.68284 rgba(99, 49,215, 77), stop:1 rgba(67, 67, 221, 170));
                }
        """

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TranscriptionUI()
    window.show()
    sys.exit(app.exec_())
