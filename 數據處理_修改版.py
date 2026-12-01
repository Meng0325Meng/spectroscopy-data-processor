import colorsys
import math
import os
import sys
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import originpro as op
import pandas as pd


def parse_spectrum_file(file_path):
    """解析光譜 TXT 檔案，提取數據與表頭資訊"""
    metadata = {}
    data_lines = []
    is_data = False

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line_str = line.strip()
            if not line_str:
                continue

            if line_str.startswith(">>>>>Begin Spectral Data<<<<<"):
                is_data = True
                continue

            if not is_data:
                if ":" in line_str:
                    key, val = line_str.split(":", 1)
                    metadata[key.strip()] = val.strip()
            else:
                parts = line_str.split()
                if len(parts) == 2:
                    data_lines.append((float(parts[0]), float(parts[1])))

    df = pd.DataFrame(data_lines, columns=["Wavelength", "Intensity"])
    return metadata, df


def generate_rainbow_colors(n):
    """生成 n 個涵蓋全光譜、高對比且不刺眼的 Rainbow 色彩 (HEX)"""
    colors = []
    if n == 1:
        return ["#2b5c8f"]

    for i in range(n):
        hue = 0.70 - (i / (n - 1)) * 0.70
        saturation = 0.80
        value = 0.85
        r, g, b = colorsys.hsv_to_rgb(hue, saturation, value)
        hex_color = f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
        colors.append(hex_color)

    return colors


def apply_labels(wks, file_paths, is_calc=False, max_name="", min_name=""):
    """統一處理 Origin 表格的 Long Name (L), Units (U), Comments (C)"""
    if not is_calc:
        wks.set_label(0, "wavelength", "L")
        wks.set_label(0, "nm", "U")
        for idx, path in enumerate(file_paths):
            filename = os.path.basename(path).replace(".txt", "")
            col_idx = idx + 1
            wks.set_label(col_idx, "transmittan", "L")
            wks.set_label(col_idx, "%", "U")
            wks.set_label(col_idx, filename, "C")
    else:
        wks.set_label(0, "wavelength", "L")
        wks.set_label(0, "nm", "U")
        wks.set_label(1, "transmittan", "L")
        wks.set_label(1, "%", "U")
        wks.set_label(1, f"MAX ({max_name})", "C")
        wks.set_label(2, "transmittan", "L")
        wks.set_label(2, "%", "U")
        wks.set_label(2, f"MIN ({min_name})", "C")
        wks.set_label(3, "Contrast", "L")
        wks.set_label(3, "a.u.", "U")
        wks.set_label(3, "(Max-Min)/(Max+Min)", "C")


def style_spectrum_graph(graph, layer, y_title, y_limits, y_step):
    """套用參考圖的座標範圍、易讀字級與四邊繪圖框。"""
    layer.axis("x").title = "wavelength (nm)"
    layer.axis("y").title = y_title
    layer.set_xlim(begin=400, end=900, step=100)
    layer.set_ylim(begin=y_limits[0], end=y_limits[1], step=y_step)
    graph.activate()
    # Tick labels 16 pt, axis titles 20 pt, and show the full rectangular frame.
    layer.lt_exec(
        "layer.x.label.pt=16; layer.y.label.pt=16; "
        "xb.fsize=20; yl.fsize=20; layer -b f 1;"
    )


def add_inplot_title(layer, text, x, y):
    """在繪圖區左上方加入粗體標題。"""
    title = layer.add_label(text, x, y)
    title.set_int("fsize", 14)
    title.set_int("bold", 1)


def export_to_origin(file_paths, opts, app_root):
    """根據勾選選項 (opts)，將數據寫入 Origin 2021"""
    try:
        if not file_paths:
            return

        if not any(opts.values()):
            messagebox.showwarning("提示", "您沒有勾選任何處理步驟！")
            return

        op.set_show(True)
        wb = op.new_book()
        default_wks = wb[0]
        sheet_count = 0

        def get_next_sheet(name):
            nonlocal sheet_count
            if sheet_count == 0:
                wks = default_wks
                wks.name = name
            else:
                wks = wb.add_sheet(name=name)
            sheet_count += 1
            return wks

        _, first_df = parse_spectrum_file(file_paths[0])
        combined_df = pd.DataFrame()
        combined_df["Wavelength"] = first_df["Wavelength"]

        for path in file_paths:
            filename = os.path.basename(path).replace(".txt", "")
            _, df = parse_spectrum_file(path)
            combined_df[filename] = df["Intensity"]

        filtered_df = combined_df[
            (combined_df["Wavelength"] >= 400) & (combined_df["Wavelength"] <= 900)
        ].reset_index(drop=True)

        df_600_800 = filtered_df[
            (filtered_df["Wavelength"] >= 600) & (filtered_df["Wavelength"] <= 800)
        ]
        sample_cols = [c for c in df_600_800.columns if c != "Wavelength"]
        max_sample_name = df_600_800[sample_cols].max().idxmax()
        min_sample_name = df_600_800[sample_cols].min().idxmin()

        max_data = filtered_df[max_sample_name]
        min_data = filtered_df[min_sample_name]
        calc_y = (max_data - min_data) / (max_data + min_data)

        minmax_curves_df = pd.DataFrame(
            {
                "Wavelength": filtered_df["Wavelength"],
                f"MAX_{max_sample_name}": max_data,
                f"MIN_{min_sample_name}": min_data,
                "Calc_Y (Max-Min)/(Max+Min)": calc_y,
            }
        )

        wks_filtered = None
        wks_calc = None

        if opts["opt_full"]:
            wks_all = get_next_sheet("Full Spectrum")
            wks_all.from_df(combined_df)
            apply_labels(wks_all, file_paths)

        if opts["opt_filter"]:
            wks_filtered = get_next_sheet("400-900nm")
            wks_filtered.from_df(filtered_df)
            apply_labels(wks_filtered, file_paths)

        if opts["opt_calc"]:
            wks_calc = get_next_sheet("Max & Min Curves")
            wks_calc.from_df(minmax_curves_df)
            apply_labels(wks_calc, file_paths, is_calc=True, max_name=max_sample_name, min_name=min_sample_name)

        num_cols = len(file_paths)
        rainbow_colors = generate_rainbow_colors(num_cols)

        if opts["opt_g1"] and wks_filtered is not None:
            graph1 = op.new_graph(template="line")
            gl1 = graph1[0]
            for idx in range(num_cols):
                p = gl1.add_plot(wks_filtered, coly=idx + 1, colx=0)
                if p:
                    try: p.color = rainbow_colors[idx]
                    except: pass
            gl1.rescale()
            style_spectrum_graph(graph1, gl1, "Transmittance (%)", (0, 100), 20)
            add_inplot_title(gl1, "Transmittance spectrum of CrPS₄", 410, 96)
            graph1.show = True

        if opts["opt_g2"] and wks_calc is not None:
            graph2 = op.new_graph(template="line")
            gl2 = graph2[0]
            p_calc = gl2.add_plot(wks_calc, coly=3, colx=0)
            if p_calc:
                try: p_calc.color = "#d9534f"
                except: pass
            gl2.rescale()
            style_spectrum_graph(graph2, gl2, "Spectral Contrast (a.u.)", (-0.1, 0.7), 0.2)
            gl2.axis("y").title = "Spectral Contrast (a.u.)"
            try: gl2.label("Legend").remove()
            except: pass
            add_inplot_title(gl2, "Spectral Contrast Analysis of the CrPS₄", 410, 0.67)
            graph2.show = True

        # 極座標圖需要先建立指定波長的數據工作表；若兩項後續處理皆未選，直接結束。
        if not (opts.get("opt_wavelength", True) or opts.get("opt_polar", True)):
            app_root.destroy()
            return

        # 先完成資料匯入並顯示圖表，再讓使用者查看圖表後選擇波長數量並輸入波長。
        wave_win = tk.Toplevel(app_root)
        wave_win.title("輸入波長並整理數據")
        wave_win.geometry("430x330")
        wave_win.configure(bg="#f2f2f2")
        tk.Label(
            wave_win,
            text=(f"前處理完成。請先在 Origin 查看圖表，再選擇波長種類數量並輸入波長。\n"
                  f"極大值樣品：{max_sample_name}　極小值樣品：{min_sample_name}"),
            font=("微軟正黑體", 10), bg="#f2f2f2", justify="left", wraplength=360
        ).pack(pady=(16, 10), padx=12)

        wavelength_entries = []
        wavelength_count = tk.IntVar(value=3)
        count_frame = tk.Frame(wave_win, bg="#f2f2f2")
        count_frame.pack(pady=4)
        tk.Label(count_frame, text="需要幾種波長：", font=("微軟正黑體", 10), bg="#f2f2f2").pack(side="left")
        count_spinbox = tk.Spinbox(count_frame, from_=1, to=20, width=5, textvariable=wavelength_count)
        count_spinbox.pack(side="left", padx=4)
        input_fields_frame = tk.Frame(wave_win, bg="#f2f2f2")
        input_fields_frame.pack(fill="both", expand=True, pady=4)

        def refresh_wavelength_inputs():
            try:
                count = int(wavelength_count.get())
            except (ValueError, tk.TclError):
                messagebox.showwarning("輸入錯誤", "波長種類數量請輸入 1 到 20。", parent=wave_win)
                return
            if not 1 <= count <= 20:
                messagebox.showwarning("輸入錯誤", "波長種類數量請輸入 1 到 20。", parent=wave_win)
                return
            for widget in input_fields_frame.winfo_children():
                widget.destroy()
            wavelength_entries.clear()
            for i in range(count):
                row = tk.Frame(input_fields_frame, bg="#f2f2f2")
                row.pack(pady=2)
                tk.Label(row, text=f"波長 {i + 1} (nm)：", font=("微軟正黑體", 10), bg="#f2f2f2").pack(side="left")
                entry = tk.Entry(row, width=18, font=("微軟正黑體", 10))
                entry.pack(side="left")
                wavelength_entries.append(entry)
            wave_win.geometry(f"430x{min(850, max(330, 205 + count * 31))}")

        tk.Button(
            count_frame, text="更新欄位", font=("微軟正黑體", 9),
            command=refresh_wavelength_inputs
        ).pack(side="left", padx=4)
        refresh_wavelength_inputs()

        def create_x1y1():
            try:
                requested_count = int(count_spinbox.get())
            except (ValueError, tk.TclError):
                messagebox.showwarning("輸入錯誤", "波長種類數量請輸入 1 到 20。", parent=wave_win)
                return
            if not 1 <= requested_count <= 20:
                messagebox.showwarning("輸入錯誤", "波長種類數量請輸入 1 到 20。", parent=wave_win)
                return
            try:
                targets = [float(entry.get().strip()) for entry in wavelength_entries]
            except ValueError:
                messagebox.showwarning("輸入錯誤", "請在每個波長欄位輸入有效數值。", parent=wave_win)
                return
            if len(targets) != requested_count:
                messagebox.showwarning("輸入錯誤", "欄位數量和波長種類數量不一致，請先更新欄位。", parent=wave_win)
                return
            if any(not math.isfinite(value) for value in targets):
                messagebox.showwarning("輸入錯誤", "波長必須是有限的數值。", parent=wave_win)
                return
            if any(value < 400 or value > 900 for value in targets):
                messagebox.showwarning("輸入錯誤", "輸入波長必須介於 400 到 900 nm。", parent=wave_win)
                return
            if any(math.isclose(a, b, rel_tol=0.0, abs_tol=1e-6)
                   for i, a in enumerate(targets) for b in targets[i + 1:]):
                messagebox.showwarning("輸入錯誤", "波長不能重複，請重新檢查輸入。", parent=wave_win)
                return
            expected_count = 37 * 3
            if len(file_paths) != expected_count:
                messagebox.showwarning(
                    "檔案數量不符",
                    f"X1/Y1 需要 111 個檔案（37 個角度，每個角度 3 筆），目前匯入 {len(file_paths)} 個。",
                    parent=wave_win
                )
                return

            # 先確認每個波長都在資料中存在，再建立任何工作表或圖表。
            matched_rows = []
            for target in targets:
                differences = (filtered_df["Wavelength"] - target).abs()
                matches = filtered_df.index[differences <= 1e-6].tolist()
                if not matches:
                    closest_idx = differences.idxmin()
                    closest_wavelength = float(filtered_df.loc[closest_idx, "Wavelength"])
                    messagebox.showwarning(
                        "找不到波長",
                        f"「400–900nm」數據中找不到 {target:g} nm。\n"
                        f"最接近的數據波長是 {closest_wavelength:g} nm。\n請確認後重新輸入。",
                        parent=wave_win
                    )
                    return
                matched_rows.append(matches[0])

            try:
                sample_columns = [c for c in filtered_df.columns if c != "Wavelength"]
                angles_x1 = [angle for angle in range(0, 351, 10) for _ in range(3)] + [360, 360, 360]
                angles_split = list(range(0, 351, 10)) + [360]
                for target, actual_idx in zip(targets, matched_rows):
                    actual_wavelength = float(filtered_df.loc[actual_idx, "Wavelength"])
                    all_values = filtered_df.loc[actual_idx, sample_columns].tolist()
                    # 最後三個檔案是無偏振原始數據；360° 與 0° 相同，複製首三筆補上。
                    polarized_values = all_values[:108]
                    values_x1 = polarized_values + polarized_values[:3]
                    # 圖中順序：無=每角度第 3 筆、反=第 1 筆、正=第 2 筆。
                    values_no = polarized_values[2::3] + polarized_values[2:3]
                    values_anti = polarized_values[0::3] + polarized_values[0:1]
                    values_pos = polarized_values[1::3] + polarized_values[1:2]
                    radial_max = max(
                        2,
                        math.ceil(max(float(v) for v in values_no + values_anti + values_pos) / 2) * 2,
                    )
                    blank_column = pd.Series([None] * len(angles_x1))
                    x2 = pd.Series(angles_split)
                    y2 = pd.Series(values_no)
                    x3 = pd.Series(angles_split)
                    y3 = pd.Series(values_anti)
                    x4 = pd.Series(angles_split)
                    y4 = pd.Series(values_pos)
                    wks_wave = get_next_sheet(f"{target:g}nm")
                    wave_df = pd.DataFrame({
                        "X1": angles_x1,
                        "Y1": values_x1,
                        "Spacer1": blank_column,
                        "X2": x2,
                        "Y2": y2,
                        "Spacer2": blank_column,
                        "X3": x3,
                        "Y3": y3,
                        "Spacer3": blank_column,
                        "X4": x4,
                        "Y4": y4,
                    })
                    wks_wave.from_df(wave_df)
                    wks_wave.cols_axis("xynxynxynxy")
                    for col, short_name in [(0, "X1"), (1, "Y1"), (3, "X2"), (4, "Y2"), (6, "X3"), (7, "Y3"), (9, "X4"), (10, "Y4")]:
                        wks_wave.set_label(col, short_name, "S")
                    for col in (2, 5, 8):
                        wks_wave.set_label(col, "", "S")
                        wks_wave.set_label(col, "", "L")
                    wks_wave.set_label(0, "Angle", "L")
                    wks_wave.set_label(0, "degree", "U")
                    wks_wave.set_label(1, "Y1", "S")
                    wks_wave.set_label(1, "Transmittance", "L")
                    wks_wave.set_label(1, "%", "U")
                    for col, condition in [(3, "無"), (6, "反"), (9, "正")]:
                        wks_wave.set_label(col, condition, "C")
                    for col in (3, 6, 9):
                        wks_wave.set_label(col, "Angle", "L")
                        wks_wave.set_label(col, "degree", "U")
                    for col in (4, 7, 10):
                        wks_wave.set_label(col, "transmittan", "L")
                        wks_wave.set_label(col, "%", "U")

                    # 每個波長的 X2/Y2、X3/Y3、X4/Y4 各自建立 θ(X)-r(Y) 極座標線加符號圖。
                    wave_tag = f"{target:g}".replace(".", "p")
                    if opts.get("opt_polar", True):
                        field_states = {
                            2: "No Magnetic Field",
                            3: "Reverse Magnetic Field",
                            4: "Forward Magnetic Field",
                        }
                        for pair_no, x_col, y_col in [(2, 3, 4), (3, 6, 7), (4, 9, 10)]:
                            graph = op.new_graph(template="POLARTHETARLINE+SYMBOL")
                            graph.name = f"Polar_{wave_tag}_X{pair_no}Y{pair_no}"
                            gl = graph[0]
                            gl.add_plot(wks_wave, coly=y_col, colx=x_col, type="?")
                            graph.activate()
                            # 固定以 0 為圓心基準、保持完整圓形比例；徑向刻度每 2 單位一格。
                            gl.lt_exec("layer -b polar 0;")
                            gl.rescale()
                            gl.set_ylim(begin=0, end=radial_max, step=2)
                            # 英數刻度與圖中標題統一使用 Times New Roman。
                            # X/Y 軸在此極座標圖中分別代表角度/徑向值；保留網格但隱藏徑向數值。
                            gl.lt_exec(
                                "layer.x.label.font=font(Times New Roman); "
                                "layer.y.label.font=font(Times New Roman); "
                                "layer.x.label.pt=12; layer.y.label.pt=12; "
                                "layer.y.showlabel=0; layer.y2.showlabel=0;"
                            )
                            try: gl.label("yl").remove()
                            except: pass
                            try: gl.label("Legend").remove()
                            except: pass
                            chart_title = (
                                f"Polarization-Dependent Transmission at "
                                f"{actual_wavelength:.3f} nm\\n({field_states[pair_no]})"
                            )
                            gl.lt_exec(
                                f'label -p 50 4 -j 1 -sa -n PolarTitle "{chart_title}"; '
                                "PolarTitle.font=font(Times New Roman); PolarTitle.fsize=12;"
                            )
                            graph.show = True
                completion = []
                if opts.get("opt_wavelength", True):
                    completion.append(f"已建立 {len(targets)} 張指定波長工作表")
                if opts.get("opt_polar", True):
                    completion.append(f"已建立 {len(targets) * 3} 張極座標圖")
                messagebox.showinfo(
                    "完成",
                    "；".join(completion) or "處理完成。",
                    parent=wave_win
                )
                wave_win.destroy()
                app_root.destroy()
            except Exception as e:
                messagebox.showerror("建立 X1/Y1 失敗", f"建立工作表時發生錯誤：\n{e}", parent=wave_win)

        submit_text = (
            "建立波長工作表與極座標圖"
            if opts.get("opt_polar", True)
            else "挑出指定波長數據"
        )
        tk.Button(
            wave_win, text=submit_text, font=("微軟正黑體", 10, "bold"),
            bg="#4CAF50", fg="white", cursor="hand2", command=create_x1y1
        ).pack(pady=12)

    except Exception as e:
        err_msg = traceback.format_exc()
        messagebox.showerror("Origin 繪圖錯誤", f"執行時發生錯誤：\n\n{e}\n\n{err_msg}")


# ==========================================
# 取得與匯出原始碼功能
# ==========================================
def get_source_code():
    """自動偵測並讀取這支程式自己的原始碼"""
    try:
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
            bundled_source = os.path.join(base_path, "數據處理_修改版.py")
            if os.path.exists(bundled_source):
                file_path = bundled_source
            else:
                return "# 找不到修改版原始碼。\n# 請確認打包時已將數據處理_修改版.py 加入程式。"
        else:
            file_path = os.path.abspath(__file__)

        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"# 讀取原始碼時發生錯誤：\n# {e}"

def open_source_window():
    """開啟原始碼檢視器視窗"""
    src_win = tk.Toplevel(root)
    src_win.title("檢視與匯出原始碼")
    src_win.geometry("700x500")
    src_win.configure(bg="#f2f2f2")

    desc_label = tk.Label(src_win, text="以下為此軟體的 Python 原始碼，您可以匯出修改：", font=("微軟正黑體", 10), bg="#f2f2f2")
    desc_label.pack(pady=10)

    code_text = scrolledtext.ScrolledText(src_win, wrap=tk.WORD, font=("Consolas", 10))
    code_text.pack(expand=True, fill="both", padx=15, pady=5)
    
    source_code = get_source_code()
    code_text.insert(tk.END, source_code)
    code_text.configure(state="disabled") 

    def save_code():
        file_path = filedialog.asksaveasfilename(
            title="儲存原始碼",
            defaultextension=".py",
            filetypes=[("Python Files", "*.py")],
            initialfile="MLD_Origin_AutoTool.py"
        )
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(source_code)
            messagebox.showinfo("成功", "原始碼已成功匯出至您的電腦！")

    save_btn = tk.Button(
        src_win, text="💾 匯出為 .py 檔 (供日後修改)", 
        font=("微軟正黑體", 11, "bold"), bg="#008CBA", fg="white", cursor="hand2", command=save_code
    )
    save_btn.pack(pady=10)


# ==========================================
# 圖形化使用者介面 (GUI) 主程式
# ==========================================
def open_file_dialog():
    selected_files = filedialog.askopenfilenames(
        title="請選擇要匯入 Origin 的光譜 TXT 檔案",
        filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
    )
    if selected_files:
        opts = {
            "opt_full": var_full.get(),
            "opt_filter": True,
            "opt_calc": var_calc.get(),
            "opt_g1": var_g1.get(),
            "opt_g2": var_g2.get(),
            "opt_wavelength": var_wavelength.get(),
            "opt_polar": var_polar.get(),
        }
        export_to_origin(selected_files, opts, root)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("MLD 光譜自動化處理工具")
    root.geometry("530x590")
    root.configure(bg="#f2f2f2") 

    title_label = tk.Label(root, text="Origin 模組化自動處理系統", font=("微軟正黑體", 16, "bold"), bg="#f2f2f2", fg="#333333")
    title_label.pack(pady=(20, 10))

    desc_label = tk.Label(root, text="請勾選需要匯出的步驟與圖表：", font=("微軟正黑體", 10), bg="#f2f2f2", fg="#666666")
    desc_label.pack(pady=5)

    var_full = tk.BooleanVar(value=True)
    var_filter = tk.BooleanVar(value=True)
    var_calc = tk.BooleanVar(value=True)
    var_g1 = tk.BooleanVar(value=True)
    var_g2 = tk.BooleanVar(value=True)

    def on_g1_check():
        if var_g1.get(): var_filter.set(True)
    def on_filter_check():
        if not var_filter.get(): var_g1.set(False)
    def on_g2_check():
        if var_g2.get(): var_calc.set(True)
    def on_calc_check():
        if not var_calc.get(): var_g2.set(False)

    frame = tk.Frame(root, bg="#f2f2f2")
    frame.pack(anchor="w", padx=50)

    tk.Checkbutton(frame, text="[數據] 建立「原始全光譜」工作表", variable=var_full, font=("微軟正黑體", 10), bg="#f2f2f2", cursor="hand2").pack(anchor="w", pady=2)
    tk.Checkbutton(frame, text="[數據] 建立「400-900nm」區段工作表", variable=var_filter, font=("微軟正黑體", 10), bg="#f2f2f2", cursor="hand2", command=on_filter_check).pack(anchor="w", pady=2)
    tk.Checkbutton(frame, text="[數據] 建立「(Max-Min)/(Max+Min)」極值運算表", variable=var_calc, font=("微軟正黑體", 10), bg="#f2f2f2", cursor="hand2", command=on_calc_check).pack(anchor="w", pady=2)
    
    tk.Frame(frame, height=2, bd=1, relief="sunken").pack(fill="x", pady=8)

    tk.Checkbutton(frame, text="[圖表] 繪製 400-900nm 彩虹光譜圖 (Graph 1)", variable=var_g1, font=("微軟正黑體", 10, "bold"), fg="#2b5c8f", bg="#f2f2f2", cursor="hand2", command=on_g1_check).pack(anchor="w", pady=2)
    tk.Checkbutton(frame, text="[圖表] 繪製極值對比折線圖 (Graph 2)", variable=var_g2, font=("微軟正黑體", 10, "bold"), fg="#d9534f", bg="#f2f2f2", cursor="hand2", command=on_g2_check).pack(anchor="w", pady=2)

    tk.Frame(frame, height=2, bd=1, relief="sunken").pack(fill="x", pady=8)
    var_wavelength = tk.BooleanVar(value=True)
    var_polar = tk.BooleanVar(value=True)

    def on_wavelength_check():
        if not var_wavelength.get():
            var_polar.set(False)

    def on_polar_check():
        if var_polar.get():
            var_wavelength.set(True)

    tk.Checkbutton(
        frame, text="[數據] 挑出指定波長數據（建立波長工作表）",
        variable=var_wavelength, font=("微軟正黑體", 10, "bold"), fg="#2b5c8f",
        bg="#f2f2f2", cursor="hand2", command=on_wavelength_check
    ).pack(anchor="w", pady=2)
    tk.Checkbutton(
        frame, text="[圖表] 繪製指定波長的極座標圖（每波長 3 張）",
        variable=var_polar, font=("微軟正黑體", 10, "bold"), fg="#8055a5",
        bg="#f2f2f2", cursor="hand2", command=on_polar_check
    ).pack(anchor="w", pady=2)
    tk.Label(
        frame, text="極座標圖需要波長數據；勾選極座標圖時會一併整理波長工作表。",
        font=("微軟正黑體", 9), bg="#f2f2f2", fg="#666666", wraplength=420, justify="left"
    ).pack(anchor="w", pady=(0, 4))

    btn_frame = tk.Frame(root, bg="#f2f2f2")
    btn_frame.pack(pady=20)

    run_btn = tk.Button(btn_frame, text="📁 選擇檔案執行", font=("微軟正黑體", 11, "bold"), bg="#4CAF50", fg="white", padx=10, cursor="hand2", command=open_file_dialog)
    run_btn.pack(side="left", padx=10)

    code_btn = tk.Button(btn_frame, text="📜 檢視/匯出原始碼", font=("微軟正黑體", 11, "bold"), bg="#555555", fg="white", padx=10, cursor="hand2", command=open_source_window)
    code_btn.pack(side="left", padx=10)

    root.mainloop()
