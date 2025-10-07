import tkinter as tk
from tkinter import filedialog
import subprocess
import threading
import os
import json

def run_conversion_process(cmd, result_label, file):
    print(f"Starting conversion for: {file}")
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1, universal_newlines=True)

        for line in process.stderr:
            print(line, end='')

        process.stdout.close()
        process.wait()
        
        if process.returncode != 0:
            raise subprocess.CalledProcessError(process.returncode, cmd, stderr=process.stderr.read())
            
        return True
    except subprocess.CalledProcessError as e:
        error_message = f"FFmpeg Error for file {file}: Command failed with exit code {e.returncode}."
        print(error_message)
        result_label.config(text=f"Error processing {file}. Check console for details.")
        return False
    except FileNotFoundError:
        result_label.config(text="Error: FFmpeg/FFprobe not found. Ensure they are installed and in your system PATH.")
        return False
    except Exception as e:
        print(f"An unexpected error occurred: {str(e)}")
        result_label.config(text=f"Unexpected Error: {str(e)}")
        return False


def convert_moflex_to_mp4(input_folder, output_folder):
    try:
        base_output_dir = os.path.join(output_folder, 'output')
        if not os.path.exists(base_output_dir):
            os.makedirs(base_output_dir)

        total_conversions = 0
        successful_conversions = 0

        for root, _, files in os.walk(input_folder):
            for file in files:
                if file.endswith(".moflex"):
                    total_conversions += 1
                    input_file = os.path.join(root, file)
                    base_filename = os.path.splitext(file)[0]
                    
                    print("-" * 50)
                    print(f"Processing: {file}")

                    ffprobe_cmd = ['ffprobe', '-v', 'error', '-select_streams', 'v', 
                                   '-show_entries', 'stream=index,codec_type', '-of', 'json', input_file]
                    
                    try:
                        probe_process = subprocess.run(ffprobe_cmd, capture_output=True, text=True, check=True)
                        stream_data = json.loads(probe_process.stdout)
                        video_streams = [s for s in stream_data.get('streams', []) if s.get('codec_type') == 'video']
                        num_video_streams = len(video_streams)
                    except subprocess.CalledProcessError as e:
                        print(f"FFprobe failed for {file}. Skipping. Error: {e.stderr.strip()}")
                        continue
                    except json.JSONDecodeError:
                        print(f"Could not parse FFprobe output for {file}. Skipping.")
                        continue


                    print(f"Video Streams Detected: {num_video_streams}")
                    
                    if num_video_streams > 1:
                        
                        moflex_output_dir = os.path.join(base_output_dir, base_filename)
                        if not os.path.exists(moflex_output_dir):
                            os.makedirs(moflex_output_dir)
                            
                        print(f"Multiple streams found. Creating directory: {moflex_output_dir}")
                        
                        all_streams_converted = True
                        for i in range(num_video_streams):
                            stream_output_file = os.path.join(moflex_output_dir, f"{base_filename}_stream_{i}.mp4")
                            
                            cmd = [
                                'ffmpeg', '-i', input_file, 
                                '-map', f'0:v:{i}',     
                                '-map', '0:a:0?',       
                                '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', 
                                '-c:a', 'aac', '-strict', 'experimental', '-b:a', '192k', 
                                stream_output_file
                            ]
                            
                            if not run_conversion_process(cmd, result_label, f"{file} (Stream {i})"):
                                all_streams_converted = False

                        if all_streams_converted:
                            successful_conversions += 1
                            
                    else:
                        
                        output_file = os.path.join(base_output_dir, base_filename + ".mp4")
                        print(f"Single stream found. Converting to: {output_file}")
                        
                        cmd = ['ffmpeg', '-i', input_file, 
                               '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', 
                               '-c:a', 'aac', '-strict', 'experimental', '-b:a', '192k', 
                               output_file]
                        
                        if run_conversion_process(cmd, result_label, file):
                            successful_conversions += 1
        
        if total_conversions > 0:
            result_label.config(text=f"Batch conversion completed. Successful files: {successful_conversions}/{total_conversions}")
        else:
             result_label.config(text="No .moflex files found in the input folder.")

    except Exception as e:
        result_label.config(text=f"Fatal Error: {str(e)}")


def start_conversion_thread():
    input_folder = input_folder_entry.get()
    output_folder = output_folder_entry.get()
    if not input_folder or not output_folder:
        result_label.config(text="Error: Please select both input and output folders.")
        return
    
    result_label.config(text="Conversion started. Check command prompt for progress...")
    threading.Thread(target=lambda: convert_moflex_to_mp4(input_folder, output_folder), daemon=True).start()

def select_input_folder():
    input_folder = filedialog.askdirectory(title="Select Folder with Moflex Files")
    input_folder_entry.delete(0, tk.END)
    input_folder_entry.insert(0, input_folder)

def select_output_folder():
    output_folder = filedialog.askdirectory(title="Select Output Folder for MP4 Files")
    output_folder_entry.delete(0, tk.END)
    output_folder_entry.insert(0, output_folder)

app = tk.Tk()
app.title("Moflex to MP4 Batch Converter")

input_folder_label = tk.Label(app, text="Select Folder with Moflex Files:")
input_folder_label.pack()
input_folder_entry = tk.Entry(app)
input_folder_entry.pack()
input_folder_button = tk.Button(app, text="Browse", command=select_input_folder)
input_folder_button.pack()

output_folder_label = tk.Label(app, text="Select Output Folder for MP4 Files:")
output_folder_label.pack()
output_folder_entry = tk.Entry(app)
output_folder_entry.pack()
output_folder_button = tk.Button(app, text="Browse", command=select_output_folder)
output_folder_button.pack()

convert_button = tk.Button(app, text="Convert to MP4", command=start_conversion_thread)
convert_button.pack()

result_label = tk.Label(app, text="")
result_label.pack()

app.mainloop()
