import sys
import os
import librosa
import librosa.display
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import soundfile as sf
import mido
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog, QLabel, QTextEdit, QHBoxLayout, QProgressBar
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QBasicTimer, QThread, pyqtSignal
import pygame
import numpy as np

class AudioPlayer(QThread):
    progress_signal = pyqtSignal(float)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        self._is_playing = False

    def run(self):
        pygame.mixer.init()
        pygame.mixer.music.load(self.file_path)
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            progress = pygame.mixer.music.get_pos() / 1000 / self.get_audio_length()
            self.progress_signal.emit(progress)
            self.msleep(100)

    def stop(self):
        self._is_playing = False

    def get_audio_length(self):
        with sf.SoundFile(self.file_path) as f:
            return len(f) / f.samplerate

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(1920, 1080)
        self.setWindowTitle('Music Transcription')
        self.set_background('QTWallpaper.jpg')

        top_layout = QHBoxLayout()
        self.file_label = QLabel('Select a .wav file:')
        self.file_button = QPushButton('Browse')
        self.file_button.clicked.connect(self.open_file_dialog)
        self.go_button = QPushButton('Go')
        self.go_button.clicked.connect(self.process_wav_file)

        top_layout.addWidget(self.file_label)
        top_layout.addWidget(self.file_button)
        top_layout.addWidget(self.go_button)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setValue(0)

        self.bpm_label = QLabel('')
        self.signature_label = QLabel('')
        self.notes_box = QTextEdit()
        self.notes_box.setReadOnly(True)
        self.notes_box.setAlignment(Qt.AlignCenter)

        self.midi_button = QPushButton('Generate MIDI')
        self.midi_button.clicked.connect(self.generate_midi)
        self.midi_button.setVisible(False)

        self.txt_button = QPushButton('Generate .txt File')
        self.txt_button.clicked.connect(self.generate_txt_file)
        self.txt_button.setVisible(False)

        self.figure = plt.figure(figsize=(10, 2))
        self.canvas = FigureCanvas(self.figure)
        self.live_notes_box = QTextEdit()
        self.live_notes_box.setReadOnly(True)
        self.play_button = QPushButton('Play Audio')
        self.play_button.clicked.connect(self.play_audio)

        bottom_layout = QVBoxLayout()
        bottom_layout.addWidget(self.canvas)
        bottom_layout.addWidget(self.play_button)
        bottom_layout.addWidget(self.live_notes_box)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.bpm_label)
        main_layout.addWidget(self.signature_label)
        main_layout.addWidget(self.notes_box)
        main_layout.addWidget(self.txt_button, alignment=Qt.AlignCenter)
        main_layout.addWidget(self.midi_button, alignment=Qt.AlignRight)
        main_layout.addLayout(bottom_layout)

        self.setLayout(main_layout)
        self.wav_file = None
        self.notes = None
        self.timer = QBasicTimer()
        self.audio_player = None
        self.y = None
        self.sr = None  # Add sample rate to store

    def set_background(self, image_path):
        self.background = QLabel(self)
        pixmap = QPixmap(image_path)
        self.background.setPixmap(pixmap)
        self.background.resize(self.size())

    def open_file_dialog(self):
        file_dialog = QFileDialog()
        file_dialog.setNameFilter('WAV Files (*.wav)')
        if file_dialog.exec_():
            file_path = file_dialog.selectedFiles()[0]
            self.file_label.setText(f'Selected: {file_path}')
            self.wav_file = file_path

    def process_wav_file(self):
        if self.wav_file:
            self.progress_bar.setValue(10)

            self.y, self.sr = librosa.load(self.wav_file)

            self.progress_bar.setValue(30)

            tempo, beats = librosa.beat.beat_track(y=self.y, sr=self.sr)

            if isinstance(tempo, (np.ndarray, list)):
                tempo = tempo.item()

            self.bpm_label.setText(f'BPM: {tempo:.2f}')
            self.signature_label.setText('Time Signature: 4/4')

            self.progress_bar.setValue(50)

            onset_frames = librosa.onset.onset_detect(y=self.y, sr=self.sr)
            onset_times = librosa.frames_to_time(onset_frames, sr=self.sr)

            pitches, magnitudes = librosa.core.piptrack(y=self.y, sr=self.sr)

            notes = self.extract_notes(onset_times, beats, pitches, magnitudes, self.sr)
            self.notes = notes

            self.progress_bar.setValue(80)

            note_display = self.format_notes_with_beats(notes)
            self.notes_box.setText(note_display)

            self.midi_button.setVisible(True)
            self.txt_button.setVisible(True)

            self.display_waveform(self.y, self.sr)

            self.progress_bar.setValue(100)

    def display_waveform(self, y, sr):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        librosa.display.waveshow(y, sr=sr, ax=ax)
        self.canvas.draw()

    def extract_notes(self, onset_times, beats, pitches, magnitudes, sr):
        notes = []
        current_beat_idx = 0
        for onset in onset_times:
            onset_frame = librosa.time_to_frames(onset, sr=sr)
            index = magnitudes[:, onset_frame].argmax()
            pitch = pitches[index, onset_frame]
            if current_beat_idx < len(beats) and onset >= beats[current_beat_idx]:
                while current_beat_idx < len(beats) and onset >= beats[current_beat_idx]:
                    if pitch > 0:
                        note = librosa.hz_to_note(pitch)
                        notes.append(note)
                    else:
                        notes.append('-')
                    current_beat_idx += 1
            if pitch > 0:
                note = librosa.hz_to_note(pitch)
                notes.append(note)
            else:
                notes.append('-')
        return notes

    def format_notes_with_beats(self, notes):
        bars_per_line = 4
        notes_per_bar = 4

        formatted_notes = ""
        current_bar = []

        for note in notes:
            current_bar.append(note)
            if len(current_bar) == notes_per_bar:
                formatted_notes += ' '.join(current_bar) + ' | '
                current_bar = []

        # Handle any remaining notes in the last bar
        if current_bar:
            formatted_notes += ' '.join(current_bar) + ' | '

        # Insert line breaks after every four bars
        formatted_notes = "\n".join([formatted_notes[i:i + 50] for i in range(0, len(formatted_notes), 50)])

        return formatted_notes

    def play_audio(self):
        if self.wav_file:
            self.audio_player = AudioPlayer(self.wav_file)
            self.audio_player.progress_signal.connect(self.update_live_transcription)
            self.audio_player.start()

    def update_live_transcription(self, progress):
        total_notes = len(self.notes)
        current_note_index = int(progress * total_notes)
        if current_note_index < total_notes:
            displayed_notes = self.notes[current_note_index]
            self.live_notes_box.setText(f"<b style='font-size: 36px; text-align: center;'>{displayed_notes}</b>")
            self.display_waveform(self.y, self.sr)  # Use self.y and self.sr

    def generate_midi(self):
        if self.notes:
            midi = mido.MidiFile()
            track = mido.MidiTrack()
            midi.tracks.append(track)

            for note in self.notes:
                midi_note = self.note_to_midi(note)
                if midi_note is not None:
                    msg = mido.Message('note_on', note=midi_note, velocity=64, time=480)
                    track.append(msg)
                    track.append(mido.Message('note_off', note=midi_note, velocity=64, time=480))

            midi.save('output.mid')
            self.file_label.setText('MIDI file generated: output.mid')

    def generate_txt_file(self):
        if self.notes:
            with open('notes.txt', 'w') as f:
                f.write('\n'.join(self.notes))
            self.file_label.setText('Notes saved in notes.txt')

    def note_to_midi(self, note):
        note_dict = {
            'C0': 12, 'C#0': 13, 'D0': 14, 'D#0': 15, 'E0': 16, 'F0': 17,
            'F#0': 18, 'G0': 19, 'G#0': 20, 'A0': 21, 'A#0': 22, 'B0': 23,
            'C1': 24, 'C#1': 25, 'D1': 26, 'D#1': 27, 'E1': 28, 'F1': 29,
            'F#1': 30, 'G1': 31, 'G#1': 32, 'A1': 33, 'A#1': 34, 'B1': 35,
            'C2': 36, 'C#2': 37, 'D2': 38, 'D#2': 39, 'E2': 40, 'F2': 41,
            'F#2': 42, 'G2': 43, 'G#2': 44, 'A2': 45, 'A#2': 46, 'B2': 47,
            'C3': 48, 'C#3': 49, 'D3': 50, 'D#3': 51, 'E3': 52, 'F3': 53,
            'F#3': 54, 'G3': 55, 'G#3': 56, 'A3': 57, 'A#3': 58, 'B3': 59,
            'C4': 60, 'C#4': 61, 'D4': 62, 'D#4': 63, 'E4': 64, 'F4': 65,
            'F#4': 66, 'G4': 67, 'G#4': 68, 'A4': 69, 'A#4': 70, 'B4': 71,
            'C5': 72, 'C#5': 73, 'D5': 74, 'D#5': 75, 'E5': 76, 'F5': 77,
            'F#5': 78, 'G5': 79, 'G#5': 80, 'A5': 81, 'A#5': 82, 'B5': 83,
            'C6': 84, 'C#6': 85, 'D6': 86, 'D#6': 87, 'E6': 88, 'F6': 89,
            'F#6': 90, 'G6': 91, 'G#6': 92, 'A6': 93, 'A#6': 94, 'B6': 95,
            'C7': 96, 'C#7': 97, 'D7': 98, 'D#7': 99, 'E7': 100, 'F7': 101,
            'F#7': 102, 'G7': 103, 'G#7': 104, 'A7': 105, 'A#7': 106, 'B7': 107,
            'C8': 108
        }
        return note_dict.get(note)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())
