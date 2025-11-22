
import cv2
import numpy

import multiprocessing

import csv
import os

import tkinter as     tk
from   tkinter import messagebox


img_exts = ('.tif', '.tiff', '.png', '.jpg', '.jpeg')

# todo
#  тоже обрати внимание:
#
obj_colors = {
    "star":    (255, 255, 255),
    "comet":   (000, 255, 000),
    "unknown": (128, 128, 128)
}

def analyze_img_part(args):
    (img_part, part_idx, img_name, dx, dy, out_dir) = args
    
    gray_img    = apply_CLAHE(img_part) 
    blur_img    = cv2.GaussianBlur(gray_img, (5, 5), 0)
    _, bin_img  = cv2.threshold(blur_img, 140, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(bin_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    objs_data = []


    for cont in contours:

    # todo: length "="" max(w,h) / min(w,h)
    #  - короче говоря, нужна протяженность объекта

        cont_area = cv2.contourArea(cont)
        x0, y0, cont_W, cont_H = cv2.boundingRect(cont)
        x = x0 + cont_W // 2 + dx  #center
        y = y0 + cont_H // 2 + dy  #center
        
        brightness = numpy.sum(gray_img[y0:(y0+cont_H),x0:(x0+cont_W)])

        # todo:
        # obj_type = classify_obj(brightness, length)
        obj_type = classify_obj(cont_area, brightness)

        color = obj_colors.get(obj_type, (000, 000, 255))
        cv2.rectangle(img_part, (x0, y0), (x0 + cont_W, y0 + cont_H), color, 2)
        cv2.putText(img_part, obj_type, (x0, y0 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        objs_data.append({
            "img_name":    img_name,
            "part_idx":    part_idx,
            "coordinates": (x, y),
            "brightness":  brightness,
            "area":        cont_area,
            "type":        obj_type,
            "size":        cont_W * cont_H
        })

    part_img_path = os.path.join(out_dir, f"{img_name}_part{part_idx}.png")
    cv2.imwrite(part_img_path, img_part)

    print(f"Finished analyzing part {part_idx} of image {img_name}")
    return objs_data

def apply_CLAHE(image):
    gray_img = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe    = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray_img)

#
# todo:
#
#  def classify_obj(brightness, length):
#    if brightness < 300:
#      return "unknown"
#    elif length > 1.1:
#      return "comet"
#    else:
#      return "star"
#
def classify_obj(area, brightness):
    if area < 100 and brightness > 700:
        return "star"
    elif area < 1000 and brightness > 300:
        return "planet"
    elif area >= 1000 and brightness > 10000:
        return "galaxy"
    else:
        return "unknown"
#

def proc_all_imgs(inp_dir, out_dir, out_csv_path, STAT_TXT):
    all_results = []
    if not os.path.exists(inp_dir):
        STAT_TXT.insert(tk.END, "Input directory does not exist!\n")
        return
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    for img_name in os.listdir(inp_dir):
        img_path = os.path.join(inp_dir, img_name)
        if img_path.lower().endswith(img_exts):
            STAT_TXT.insert(tk.END, f"Processing {img_name} ...\n")
            STAT_TXT.update_idletasks()
            objs_data = process_img(img_path, out_dir)
            all_results.extend(objs_data)
    with open(out_csv_path, mode='w', newline='') as csvFile:
        field_names = ['img_name', 'part_idx', 'coordinates', 'brightness', 'area', 'type', 'size']
        csv_writer  = csv.DictWriter(csvFile, fieldnames=field_names)
        csv_writer.writeheader()
        for obj_data in all_results:
            csv_writer.writerow({
                'img_name':    obj_data['img_name'],
                'type':        obj_data['type'],
                'coordinates': obj_data['coordinates'],
                'part_idx':    obj_data['part_idx'],
                'brightness':  obj_data['brightness'],
                'area':        obj_data['area'],
                'size':        obj_data['size']
            })
    STAT_TXT.insert(tk.END, f"Complete. Results saved to {out_csv_path}\n")

def process_img(img_path, out_dir):
    image = cv2.imread(img_path)
    img_name = os.path.basename(img_path)
    img_parts = split_img(image, 500) #!!! image.w / N, image.h / M
    args = [
        (part, part_idx, img_name, dx, y, out_dir) 
        for part, dx, y, part_idx
        in img_parts
    ]
    cores_num = os.cpu_count()
    if isinstance(cores_num, int):
        cores_num = max(1, cores_num - 1)
    else:
        cores_num = 1
    with multiprocessing.Pool(processes=cores_num) as pool:
        results = pool.map(analyze_img_part, args)
    all_obj_data = []
    for obj_data in results:
        all_obj_data.extend(obj_data)
    return all_obj_data

#
# todo: вместо d: два аргумента:
#  dx (см.ниже: получить из ENT_X: tk.Entry),
#  dy (см.ниже: получить из ENT_Y: tk.Entry)
# 
def split_img(image, d=1000):
    h, w, _ = image.shape
    img_parts = []  # (part, x0, y0, part_idx)
    idx = 0
    for y in range(0, h, d):
        for x in range(0, w, d):
            part = image[y:(y+d),x:(x+d)]
            img_parts.append((part, x, y, idx))
            idx += 1
    return img_parts

def start_proc():
    inp_dir = INP_DIR_ENT.get()
    out_dir = OUT_DIR_ENT.get()
    out_csv_path = os.path.join(out_dir, 'data.csv')
    if not inp_dir or not out_dir:
        messagebox.showerror("Error", "Select both directories")
        return
    STAT_TXT.delete(1.0, tk.END)
    proc_all_imgs(inp_dir, out_dir, out_csv_path, STAT_TXT)


# Binds for INP_DIR_ENT:

def check_inp_path(dir_path: str) -> bool:
    if not os.path.exists(dir_path):
        return False
    if not os.path.isdir(dir_path):
        return False
    for name in os.listdir(dir_path):
        full = os.path.join(dir_path, name)
        if not os.path.isfile(full):
            continue
        if name.lower().endswith(img_exts):
            return True
    return False

def out_INPDIR(event):
    val = INP_DIR_ENT.get()
    if not val:
        val = "./img/"
        INP_DIR_ENT.insert(0, val)
    if check_inp_path(val):
        INP_DIR_ENT.configure(background='light green')
    else:
        INP_DIR_ENT.configure(background='light coral')

def on_INPDIR(event):
    INP_DIR_ENT.selection_clear()
    INP_DIR_ENT.configure(background='white')

# Binds for OUT_DIR_ENT:

def check_out_path(dir_path: str) -> bool:
    if not os.path.exists(dir_path):
        return False
    if not os.path.isdir(dir_path):
        return False
    return True

def out_OUTDIR(event):
    val = OUT_DIR_ENT.get()
    if not val:
        val = "./img/out/"
        OUT_DIR_ENT.insert(0, val)
    if check_out_path(val):
        OUT_DIR_ENT.configure(background='light green')
    else:
        OUT_DIR_ENT.configure(background='light coral')

def on_OUTDIR(event):
    OUT_DIR_ENT.selection_clear()
    OUT_DIR_ENT.configure(background='white')


if __name__ == "__main__":

##################

    ### DISP ###
    DISP = tk.Tk()
    DISP.title("Space Objects Detection")
    padx=10
    ### ROW_0 ###
    ROW_0 = tk.Frame(DISP)
    ROW_0.grid(row=0, column=0, padx=padx, pady=(10,10), sticky='nsew')
    ##
    B_0 = tk.Frame(ROW_0, borderwidth=3, relief=tk.SUNKEN, height=1)
    B_0.grid(row=0, column=0, sticky='nsew')
    INP_DIR_ENT = tk.Entry(B_0, borderwidth=10, relief=tk.FLAT)
    INP_DIR_ENT.pack(fill='both', expand=True)
    INP_DIR_ENT.bind('<Map>',      out_INPDIR)
    INP_DIR_ENT.bind('<FocusIn>',  on_INPDIR)
    INP_DIR_ENT.bind('<FocusOut>', out_INPDIR)
    ### ROW_1 ###
    ROW_1 = tk.Frame(DISP)
    ROW_1.grid(row=1, column=0, padx=padx, pady=(0,10), sticky='nsew')
    ##
    B_1 = tk.Frame(ROW_1, borderwidth=3, relief=tk.SUNKEN, height=1)
    B_1.grid(row=0, column=0, sticky='nsew')
    OUT_DIR_ENT = tk.Entry(B_1, borderwidth=10, relief=tk.FLAT)
    OUT_DIR_ENT.pack(fill='both', expand=True)
    OUT_DIR_ENT.bind('<Map>',      out_OUTDIR)
    OUT_DIR_ENT.bind('<FocusIn>',  on_OUTDIR)
    OUT_DIR_ENT.bind('<FocusOut>', out_OUTDIR)
    ##! ROW_2 ###
    ROW_2 = tk.Frame(DISP)
    ROW_2.grid(row=2, column=0, padx=padx, pady=(0,10), sticky='nsew')
    #! 20
    B_20 = tk.Frame(ROW_2, borderwidth=3, relief=tk.SUNKEN, height=1)
    B_20.grid(row=0, column=0, sticky='nsew')
    #
    # todo: брать из ENT_X: dx: для split_img(image, dx=500, dy=500)
    #
    ENT_X = tk.Entry(B_20, borderwidth=10, relief=tk.FLAT)
    ENT_X.insert(0, "500")
    ENT_X.pack(fill='both', expand=True)
    #! 21
    B_21 = tk.Frame(ROW_2, borderwidth=3, relief=tk.SUNKEN, height=1)
    B_21.grid(row=0, column=1, sticky='nsew')
    #
    # todo: брать из ENT_Y: dy: для split_img(image, dx=500, dy=500)
    #
    ENT_Y = tk.Entry(B_21, borderwidth=10, relief=tk.FLAT)
    ENT_Y.insert(0, "500")
    ENT_Y.pack(fill='both', expand=True)
    #! 22
    B_22 = tk.Frame(ROW_2, borderwidth=3, relief=tk.SUNKEN)
    B_22.grid(row=0, column=2, sticky='nsew')
    PROC_BTN = tk.Button(B_22, text="Process images", command=start_proc)
    PROC_BTN.pack(fill='both', expand=True)
    ### ROW_3 ###
    ROW_3 = tk.Frame(DISP)
    ROW_3.grid(row=3, column=0, padx=padx, pady=(0,10), sticky='nsew')
    B_3 = tk.Frame(ROW_3, borderwidth=3, relief=tk.SUNKEN)
    B_3.grid(row=0, column=0, sticky='nsew')
    STAT_TXT = tk.Text(B_3, height=1, padx=10, relief=tk.FLAT)
    STAT_TXT.pack(side='left', fill='both', expand=True)

##################

    # DISP
    DISP.grid_columnconfigure(0, weight=1)
    DISP.grid_rowconfigure(0, weight=0,  minsize=70)  # ROW_0
    DISP.grid_rowconfigure(1, weight=0,  minsize=70)  # ROW_1
    DISP.grid_rowconfigure(2, weight=0,  minsize=70)  # ROW_2
    DISP.grid_rowconfigure(3, weight=13, minsize=130) # ROW_3
    # ROW_0
    ROW_0.grid_rowconfigure(0, weight=1)
    ROW_0.grid_columnconfigure(0, weight=1)
    # ROW_1
    ROW_1.grid_rowconfigure(0, weight=1)
    ROW_1.grid_columnconfigure(0, weight=1)
    # ROW_2
    ROW_2.grid_rowconfigure(0, weight=1)
    ROW_2.grid_columnconfigure(0, weight=1)
    ROW_2.grid_columnconfigure(1, weight=1)
    ROW_2.grid_columnconfigure(2, weight=1)
    # ROW_3
    ROW_3.grid_rowconfigure(0, weight=1)
    ROW_3.grid_columnconfigure(0, weight=1)

    DISP.mainloop()
