"""
===========================================================================================================================
6/26/2026: PowerDC Automation Code File
1. Disables All Nets -> Loops Through CSV File and Enables the Nets being used -> moves nets to PowerNets/GroundNets
2. Sets up Sinks (Doesn't Link Pins yet)
===========================================================================================================================
"""

import csv
import tkinter as tk
from tkinter import filedialog, messagebox

# ** FUNCTIONS**


def open_file():
    file_path = filedialog.askopenfilename(
        title="Select Board File",
        filetypes=[("Allegro Boards", "*.brd"), ("All Files", "*.*")],
    )
    if file_path:
        entry_window.delete(0, tk.END)
        entry_window.insert(0, file_path)


def open_csv_file():
    file_path = filedialog.askopenfilename(
        title="Select Stackup CSV File",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
    )
    if file_path:
        csv_entry_window.delete(0, tk.END)
        csv_entry_window.insert(0, file_path)


def open_vrm_csv_file():
    file_path = filedialog.askopenfilename(
        title="Select VRM/Sink CSV File",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
    )
    if file_path:
        vrm_entry_window.delete(0, tk.END)
        vrm_entry_window.insert(0, file_path)

def access_vrm_csv_info():
    # Parses the chosen VRM CSV file and returns the cell values as a list of dictionaries
    vrm_csv_path = vrm_entry_window.get()

    if (
        not vrm_csv_path
        or vrm_csv_path == "Select VRM/Sink/Discrete .csv file..."
    ):
        return []

    parsed_rows = []
    try:
        with open(vrm_csv_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Strip spaces from keys and values to ensure clean strings
                cleaned_row = {
                    k.strip(): v.strip()
                    for k, v in row.items()
                    if k is not None
                }
                parsed_rows.append(cleaned_row)
        return parsed_rows
    except Exception as e:
        messagebox.showerror("Error", f"Could not parse VRM CSV: {e}")
        return []


def save_to_output():
    chosen_file = entry_window.get()
    csv_file = csv_entry_window.get()

    if (
        not chosen_file
        or not csv_file
        # or not vrm_file
        or chosen_file == "Select .brd file..."
        or csv_file == "Select stackup .csv file..."
        # or vrm_file == "Select VRM/Sink/Discrete .csv file..."
    ):
        messagebox.showwarning(
            "Warning", "Please fill out all file selections first!"
        )
        return

    # Grab the returned row list from access_vrm_csv_info
    vrm_cells = access_vrm_csv_info()

    if not vrm_cells:
        messagebox.showwarning(
            "Warning",
            "No valid VRM rows found. Make sure the file is selected and not empty.",
        )
        return

    clean_path = chosen_file.removesuffix(".brd")

    try:
        with open("output.py", "w", encoding="utf-8") as output_file:
            # Import sigrity library
            output_file.write("import sigrity\n\n")

            # Initialize project
            output_file.write("prj = sigrity.get_project()\n\n")

            # Open board file and save as .spd file
            output_file.write(f"prj.open_document(r'{chosen_file}')\n")
            output_file.write(f"prj.save_document(r'{clean_path}.spd')\n\n")

            # Import stackup CSV
            output_file.write("layerMgr = prj.LayerManager\n")
            output_file.write(f"layerMgr.import_stackup(r'{csv_file}')\n\n")
            
            # Initialize NetMgr **6/26/2026 Code Changes**
            output_file.write("netMgr = prj.NetManager\n")
            
            # Disable All Nets **6/26/2026 Code Changes**
            output_file.write("netMgr.enable_net({'all':True,'Enable':False})\n\n")
            
            # Initialize Element Manager and process the VRM info from the CSV file
            output_file.write("ETSetUp = prj.ETSetUp\n")
            output_file.write("ElementMgr = ETSetUp.ElementMgr\n")

            for row in vrm_cells:
                # Access VRM info from CSV File
                vrm_name = row.get("VRM_Name")
                pos_pin = row.get("Positive_Pin")
                neg_pin = row.get("Negative_Pin")
                volt = row.get("Sense_Voltage (V)")
                
                # Access Sink info from CSV File **6/26/2026 Code Changes**
                sink_name = row.get("Sink_Name")
                upper_tol = row.get("Upper_Tolerance (+%)")
                lower_tol = row.get("Lower_Tolerance (-%)")
                curr = row.get("Current (A)")
                nom_volt = row.get("Nominal_Voltage (V)")
    
                # Classify Nets as PowerNets **6/26/2026 Code Changes**
                output_file.write(f"netMgr.move_net({{'ParentNet': 'PowerNets', 'NetName': '{pos_pin}'}})\n")

                # Classify Nets as GroundNets **6/26/2026 Code Changes**
                output_file.write(f"netMgr.move_net({{'ParentNet': 'GroundNets', 'NetName': '{neg_pin}'}})\n")
                
                # Enable Nets Being Used (WILL BE CHANGED IN THE FUTURE TO LOOP THROUGH CSV FILES EFFICIENTLY) **6/26/2026 Code Changes**
                output_file.write(f"netMgr.enable_net({{'NetName': '{pos_pin},PowerNets', 'Enable': True}})\n")
                output_file.write(f"netMgr.enable_net({{'NetName': '{neg_pin},GroundNets', 'Enable': True}})\n")

                # Set Power and Ground Pairs **6/26/2026 Code Changes**
                output_file.write(f"netMgr.classify_as_power_gnd_pair({{'NetName': '{pos_pin},{neg_pin}'}})\n")

                # Set VRM
                output_file.write(
                    f"ElementMgr.add_electrical_element(sigrity.ElementType.VRM, "
                    f"{{'Nets': '{pos_pin},{neg_pin}', 'voltage': '{volt}', 'ckt': ['{vrm_name}']}}, "
                    f"'-auto')\n"
                )

                # Set Sink **6/26/2026 Code Changes**
                output_file.write(
                    f"ElementMgr.add_electrical_element(sigrity.ElementType.Sink,"
                    f"{{'autoAddNodesOnPads':'0','upperTolerance':'{upper_tol},%','lowerTolerance':'{lower_tol},%',"
                    f"'current':'{curr}','model':'Equal Current','pfMode':'Worst',"
                    f"'Name':['{sink_name}'],'voltage':'{nom_volt}'}},"
                    f"'-manual')\n"
                )
            
        messagebox.showinfo(
            "Success", "Successfully created and wrote to output.py!"
        )
    except Exception as e:
        messagebox.showerror("Error", f"An error occurred: {e}")


# **UI INFORMATION**

root = tk.Tk()
root.title("PowerDC Automation")
root.geometry("550x220")  # Adjusted window sizing height for the 3rd row layout
root.configure(bg="#111111")

# --- ROW 1: Board File Selection ---
row_frame = tk.Frame(root, bg="#111111")
row_frame.pack(pady=(15, 5), padx=10, fill=tk.X)

entry_window = tk.Entry(
    row_frame,
    font=("Arial", 10),
    bg="#FFFFFF",
    fg="#000000",
    insertbackground="black",
    width=60,
)
entry_window.pack(side=tk.LEFT, padx=(0, 10))
entry_window.insert(0, "Select .brd file...")

open_button = tk.Button(
    row_frame,
    text="Browse Board",
    command=open_file,
    bg="#FFFFFF",
    fg="#000000",
    activebackground="#EEEEEE",
    relief=tk.GROOVE,
    width=12,
)
open_button.pack(side=tk.LEFT)


# --- ROW 2: CSV Stackup Selection ---
csv_row_frame = tk.Frame(root, bg="#111111")
csv_row_frame.pack(pady=5, padx=10, fill=tk.X)

csv_entry_window = tk.Entry(
    csv_row_frame,
    font=("Arial", 10),
    bg="#FFFFFF",
    fg="#000000",
    insertbackground="black",
    width=60,
)
csv_entry_window.pack(side=tk.LEFT, padx=(0, 10))
csv_entry_window.insert(0, "Select stackup .csv file...")

csv_open_button = tk.Button(
    csv_row_frame,
    text="Browse CSV",
    command=open_csv_file,
    bg="#FFFFFF",
    fg="#000000",
    activebackground="#EEEEEE",
    relief=tk.GROOVE,
    width=12,
)
csv_open_button.pack(side=tk.LEFT)


# --- ROW 3: VRM/Sink/Discrete CSV Selection ---
vrm_row_frame = tk.Frame(root, bg="#111111")
vrm_row_frame.pack(pady=5, padx=10, fill=tk.X)

vrm_entry_window = tk.Entry(
    vrm_row_frame,
    font=("Arial", 10),
    bg="#FFFFFF",
    fg="#000000",
    insertbackground="black",
    width=60,
)
vrm_entry_window.pack(side=tk.LEFT, padx=(0, 10))
vrm_entry_window.insert(0, "Select VRM/Sink/Discrete .csv file...")

vrm_open_button = tk.Button(
    vrm_row_frame,
    text="Browse VRM CSV",
    command=open_vrm_csv_file,
    bg="#FFFFFF",
    fg="#000000",
    activebackground="#EEEEEE",
    relief=tk.GROOVE,
    width=12,
)
vrm_open_button.pack(side=tk.LEFT)


# --- ROW 4: Action Execution Button ---
save_button = tk.Button(
    root,
    text="Generate Python File",
    command=save_to_output,
    bg="#D32F2F",
    fg="#FFFFFF",
    activebackground="#B71C1C",
    activeforeground="#FFFFFF",
    font=("Arial", 10, "bold"),
    relief=tk.RAISED,
    padx=10,
)
save_button.pack(pady=15)

root.mainloop()
