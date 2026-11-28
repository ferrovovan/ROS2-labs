# ПР09 · Восприятие: от картинки к измерению

Две части на одном неизменном детекторе красных областей
(`.course-kit/v1/fixtures/pr09`):

1. **Метрики и утечка.** `data/manifest.json` скопирован из
   `manifest-leaky.json` — с намеренно испорченным разбиением по `capture_id`.
   На нём baseline даёт F1 = 1.0 (`evidence/pr09/metrics-before.json`), но
   evaluator фиксирует `split_valid: false`; без `--allow-leak` отказывает
   (`evidence/pr09/defect-symptom.txt`). Исправленное по контракту разбиение
   (capture-a/b → calibration, capture-c/d → test) даёт честные
   **precision/recall/F1 = 0.5** — FN тёмного объекта `sample-05` и FP красной
   области-фона `sample-06` (`evidence/pr09/metrics.json`, разбор в
   `evidence/pr09/errors.md`).
2. **ROS-выдача.** Пакет `perception_baseline` (ament_python): чистое ядро
   `detector.py` (netpbm-парсеры, связные области, проекция пинхола) и нода
   `perception_node`: `/camera/image_raw` + `/camera/depth/image_raw` →
   `vision_msgs/Detection2DArray` (`/perception/detections_2d`),
   `Detection3DArray` (`/perception/objects_3d`) и `DiagnosticArray`
   (`/perception/status`). Глубина ищется в буфере по stamp c ограниченным
   ожиданием; при отказе (zero/missing depth, mismatch stamp/frame) 3D пустой
   с причиной — координаты не выдумываются, 2D остаётся. Живой показ:
   `evidence/pr09/live-fixed.txt` (x=0.1875, z=1.0 — формула из fixture README).

Тесты: `Summary: 8 tests, 0 errors, 0 failures` (`evidence/pr09/tests.txt`) —
сверка ядра с предсказаниями публичного evaluator, геометрия по формуле и все
четыре отказа привязки.

## Изоляция

Свой контейнер `pr09-humble`, DDS-домен **18**, Gazebo не используется.
Команды прогона и остановки — в [GUIDE.md](GUIDE.md).
