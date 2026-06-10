# Headroom Config

Thu muc nay cau hinh lane `Headroom` cho project.

Muc dich:

- tao `context pack` gon tu tai lieu active cua project
- ho tro wrap agent nhu `codex` / `claude` bang `headroom wrap ...`
- giu lane nay optional, khong anh huong bot portal/SQLite/export neu khong dung

File chinh:

```text
config/headroom/headroom_user_config.json
```

Rule:

- `enabled=false` = project van van hanh binh thuong, khong co dependency bat buoc.
- Profile mac dinh la `core`: chi doc `repo core compact context`.
- Profile `full` chi dung khi user muon `doc lai`, `doc het`, `audit full`, hoac `deep review`.
- `context_profiles.*.include_files` chi nen tro vao tai lieu active, khong tro vao archive docs.
- `runtime/headroom/` la noi sinh context pack va manifest theo tung profile.
- Headroom la lane ho tro context/handoff cho agent, khong chen vao worker portal.
- Mac dinh da duoc chinh theo huong `compact`: it file hon, moi file bi cat ngan hon,
  va co phan `Tom tat nhanh` o dau pack de giam token lang phi.

Install goi y:

```cmd
launchers\setup.bat
```

Sau do tra loi `Y` o cau hoi cai them Headroom, hoac chay:

```cmd
%LOCALAPPDATA%\AIAGENT-PROJECT\business-violation-system\venv\Scripts\python.exe -m pip install -r requirements-headroom.txt
```

Run:

```cmd
launchers\run_headroom_context_bridge.bat
```

Ket qua:

- `core` -> `runtime/headroom/project_context_pack_core.md`
- `full` -> `runtime/headroom/project_context_pack_full.md`
