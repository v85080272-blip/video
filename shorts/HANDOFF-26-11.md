# Передача пяти выпусков History_real

Срез на 29 ноября 2026 года. Базовый коммит ветки `claude/real-stories` — `da735ea`. Подборка от 26 ноября описана в [CODEX-batch-26-11.md](CODEX-batch-26-11.md).

В каждой папке выпуска уже есть восемь кадров в `img/`, сценарий и тексты с ударениями в `voice/script.json`, монтаж в `src/` и `render.mjs`, README и исходные инструменты в `tools/`. Общий сценарий восстановления для облачной среды — [handoff_26_11.py](tools/handoff_26_11.py). В пяти `tools/mix.py` добавлена возможность указать папку с оригинальными эффектами через `SHORTS_SFX_DIR`.

| Выпуск | Сохранившиеся исходники | Дубли, реплики, voice.wav и words.json | Записи эффектов, MP4 и обложка |
| --- | --- | --- | --- |
| Зиганшин | [ziganshin-barge](ziganshin-barge/) | Переданы восемь реплик Amid Hasan, `voice.wav` для монтажа и [таймкоды слов](ziganshin-barge/voice/words.json) | Не найдены. Ожидаются `out/49-dnei-v-okeane.mp4` и `out/49-dnei-v-okeane-cover.jpg` |
| «Челюскин» | [chelyuskin-ice](chelyuskin-ice/) | Не найдены | Не найдены. Ожидаются `out/chelyuskin-104-na-ldine.mp4` и `out/chelyuskin-104-na-ldine-cover.jpg` |
| Карина | [karina-taiga](karina-taiga/) | Не найдены | Не найдены. Ожидаются `out/karina-12-dnei-v-taige.mp4` и `out/karina-12-dnei-v-taige-cover.jpg` |
| Маресьев | [maresyev-forest](maresyev-forest/) | Не найдены | Не найдены. Ожидаются `out/18-dnei-po-lesu.mp4` и `out/18-dnei-po-lesu-cover.jpg` |
| «Восход‑2» | [voskhod-taiga](voskhod-taiga/) | Не найдены | Не найдены. Ожидаются `out/iz-kosmosa-v-taigu.mp4` и `out/iz-kosmosa-v-taigu-cover.jpg` |

Проверены локальные папки `E:/video`, включая `production` и «Архив облака», `E:/claude_video`, загрузки, рабочий стол и доступный scratchpad Claude. В scratchpad были промпты и копии кадров. Старый облачный путь `/home/user/work` в текущей среде недоступен. Оттуда нужны исходные дубли, `shorts-sfx/`, пять `*-build.sh` и файлы генерации проекта `scratchpad/gen/`, если их удастся восстановить. Для повторной сборки из уже существующего кода достаточно шагов ниже. Списки имён записей эффектов есть в README каждого выпуска и в его монтажных подсказках.

## Озвучка Зиганшина от 30 ноября

Полный сценарий с ударениями переозвучен через API ElevenLabs сохранённым голосом **Amid Hasan (taiga)**, модель **Eleven Multilingual v2**. В архиве лежат восемь исходных MP3 в `takes/`, `voice.wav` (монтажный WAV, моно, 48 кГц, ускорение 1,12×) и `words.json` (таймкоды, полученные при синтезе и пересчитанные для монтажного WAV).

[Скачать архив озвучки Зиганшина](https://github.com/v85080272-blip/video/releases/download/history-real-ziganshin-voice-2026-11-30/history-real-ziganshin-voice.zip)

В облачной сессии из корня репозитория:

```sh
mkdir -p shorts/ziganshin-barge/build
curl -fL -o /tmp/history-real-ziganshin-voice.zip https://github.com/v85080272-blip/video/releases/download/history-real-ziganshin-voice-2026-11-30/history-real-ziganshin-voice.zip
unzip -j /tmp/history-real-ziganshin-voice.zip voice.wav -d shorts/ziganshin-barge/build
cp shorts/ziganshin-barge/voice/words.json shorts/ziganshin-barge/build/words.json
npm --prefix shorts/ziganshin-barge install --no-audit --no-fund
python3 shorts/tools/handoff_26_11.py render ziganshin-barge
```

## Повторная сборка в облаке

Выполнять из корня репозитория. Нужны Python 3, Node.js, npm и FFmpeg. Пакет для рендера ставится отдельно в каждой папке. Шрифты берутся из существующей ссылки `fonts` на `shorts/chernobyl-worms/fonts`. Если Windows хранит её как текстовый файл, для локальной сборки используйте копию проекта с настоящей папкой шрифтов.

```sh
npm --prefix shorts/ziganshin-barge install --no-audit --no-fund
python3 shorts/tools/handoff_26_11.py voice ziganshin-barge
python3 shorts/tools/handoff_26_11.py render ziganshin-barge
```

Повторите команды с именем каждой папки из таблицы. Команда `voice` берёт ID голоса, модель и настройки из `tools/el_takes.py`, произносит `tts` с ударениями и собирает `build/voice.wav` и `build/words.json` из реальных таймингов ElevenLabs. Кэш реплик находится в `build/elevenlabs/`. Для доступа нужен настроенный `ELEVENLABS_API_KEY` или его подстановка через сетевой секрет на `api.elevenlabs.io`. После озвучки проверьте ударения и синхронизацию.

Если сохранились настоящие `voice.wav` и соответствующий ему `words.json`, положите оба в `build/` нужного выпуска и запустите только `render`. Команда без `--sfx-dir` соберёт версию с рассказчиком. Для сборки с восстановленными MP3 эффектов установите `numpy`, `scipy`, `soundfile` и передайте `render` путь `--sfx-dir /path/to/shorts-sfx`. Будут использованы существующие `tools/music.py` и `tools/mix.py`.

Архив озвучки Зиганшина прикреплён к GitHub Release. Папки `build/` и `out/` служат для локальных результатов. Для остальных выпусков переданы документация и код.
