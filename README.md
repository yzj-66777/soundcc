SoundCC
SoundCC is a Windows desktop tool for generating Chinese WAV files in batches. It is designed for workflows where many short voice prompts need to be produced from a spreadsheet, such as system announcements, welcome messages, reminder tones, and other Chinese text-to-speech audio assets.

SoundCC 是一个用于批量生成中文 WAV 音频文件的 Windows 桌面工具。它适合把表格中的多条文本一次性转换成语音，例如系统提示音、欢迎语、提醒音、播报文案等中文语音素材。

Setup
Create the virtual environment inside this project so dependencies stay on the project drive:

请在项目目录内创建虚拟环境，这样依赖包会保存在当前项目文件夹中，便于管理和迁移：

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Run
Start the desktop app with Python:

可以使用下面的命令启动桌面程序：

.\.venv\Scripts\python.exe app.py
You can also double-click run_soundcc.bat after setup.

完成环境配置后，也可以直接双击 run_soundcc.bat 启动程序。

Voices
The app uses the Windows offline SAPI voices installed on the computer. For Chinese output, install a Chinese Windows voice pack if the voice dropdown does not show a Chinese voice.

程序默认使用 Windows 系统中已经安装的离线 SAPI 语音。如果下拉列表中没有中文发音人，请先在 Windows 设置中安装中文语音包。

The voice dropdown also supports the two voices from G:\语音软件:

语音下拉列表还支持 G:\语音软件 目录中的两个发音人：

小妍（女声，G盘语音软件）
小宇（男声，G盘语音软件）
These two voices use the 32-bit msc.dll from G:\语音软件, so the app launches F:\Apps\Python313-32\python.exe as a helper process when either one is selected.

这两个发音人依赖 G:\语音软件 中的 32 位 msc.dll。当选择小妍或小宇时，程序会调用 F:\Apps\Python313-32\python.exe 作为辅助进程来完成语音合成。

Spreadsheet Format
Use .xlsx or .csv files with these columns:

请使用 .xlsx 或 .csv 表格文件，并包含下面两列：

文件名,文本内容
欢迎语,欢迎使用本系统
提示音1,请稍候
Each valid row generates one .wav file in the selected output folder.

每一行有效数据都会在选定的输出目录中生成一个对应的 .wav 音频文件。

Rows with an empty 文件名 or 文本内容 are skipped and shown in the log. Windows-invalid filename characters are replaced with _, and duplicate names receive suffixes such as _2.

如果某一行的 文件名 或 文本内容 为空，程序会跳过该行并在日志中提示。Windows 文件名中不允许使用的字符会自动替换为 _，重复文件名会自动追加 _2 之类的后缀，避免覆盖已有结果。

Notes
Keep the virtual environment in .venv so Python packages stay inside this project folder.
Choose an output folder on a non-system drive if you want generated WAV files away from C drive.
Some restricted sandboxes block Windows SAPI speech calls. Running the app normally on Windows allows SAPI to write WAV files.
注意事项
建议把虚拟环境保留在 .venv 目录中，方便让项目依赖和系统 Python 环境分开。
如果不希望生成的 WAV 文件保存在 C 盘，可以在程序中选择其他磁盘上的输出目录。
某些受限沙箱环境可能会阻止 Windows SAPI 语音调用。正常在 Windows 桌面环境中运行程序时，SAPI 可以生成 WAV 文件。
