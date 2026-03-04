"""Audio capture from microphone."""
import wave
import tempfile
from pathlib import Path
from typing import Optional, Callable
import pyaudio
from src.config import SAMPLE_RATE, CHANNELS, CHUNK_SIZE

class AudioCapture:
    """Capture audio from default microphone."""
    
    def __init__(self, on_level_callback: Optional[Callable[[float], None]] = None):
        self.audio = pyaudio.PyAudio()
        self.is_recording = False
        self._frames = []
        self.on_level_callback = on_level_callback
    
    def start_recording(self) -> None:
        """Start recording from microphone."""
        self._frames = []
        self.stream = self.audio.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=SAMPLE_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE,
            stream_callback=self._callback
        )
        self.is_recording = True
        self.stream.start_stream()
    
    def _callback(self, data, frame_count, time_info, status):
        """Callback for audio stream."""
        if self.is_recording:
            self._frames.append(data)
            # Calculate audio level for visualization
            if self.on_level_callback:
                import struct
                levels = struct.unpack(f'{len(data)//2}h', data)
                rms = (sum(l*l for l in levels) / len(levels)) ** 0.5
                self.on_level_callback(rms / 32768.0)  # Normalize to 0-1
        return (data, pyaudio.paContinue)
    
    def stop_recording(self) -> str:
        """Stop recording and return path to WAV file."""
        self.is_recording = False
        if hasattr(self, 'stream'):
            self.stream.stop_stream()
            self.stream.close()
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            wf = wave.open(f.name, 'wb')
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(self.audio.get_sample_size(pyaudio.paInt16))
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(b''.join(self._frames))
            wf.close()
            return f.name
    
    def cleanup(self) -> None:
        """Cleanup audio resources."""
        self.audio.terminate()
