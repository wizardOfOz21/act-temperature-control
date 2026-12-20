# Отчёт по практике

- Модель MVC описана в корневом каталоге проекта в файле _models/model-view-controller-model/model.txt.
- Текст редактируй в model/report/sections/, порядок разделов в model/report/full.tex, общие реквизиты в model/report/details.tex. ФИО, группу и руководителя храни в details.local.tex рядом с details.tex.
- Оформление PDF и DOCX находится в view/src/, генераторы в view/tooling/. Не редактируй результаты сборки вместо модели.
- Запускай ./controller/build.sh для обоих форматов. Режим pdf собирает оба PDF, docx — только отчёт в Word. Для отдельного задания запускай ./controller/build.sh assignment. Текст задания хранится в model/report/tasks.tex, макет в view/src/pdf/assignment.tex.
- Если контрольная сумма DOCX изменилась, сначала сравни рабочий документ с моделью и перенеси ручные правки в исходники. Сохрани авторские формулировки. Только после сверки зафиксируй обработанную редакцию командой shasum -a 256 view/build/report.docx | cut -d' ' -f1 > view/build/report.docx.sha256 и пересобери.
- После сборки проверь обе версии отчёта. В Git включай реквизиты, готовые PDF, DOCX и контрольную сумму DOCX. Временные файлы и зависимости оставляй локально.
