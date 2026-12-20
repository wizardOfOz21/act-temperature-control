# ===================================================

# Записывать заданную температуру
# engee.set_log("pid_manual_tuning", "tmpr_nominal/1")

# # Записывать фактическую температуру
# engee.set_log("pid_manual_tuning", "termo-object/1")


# data = engee.run("pid_manual_tuning"; verbose=true)

# @show data

# @show collect(keys(data))

# x = collect(data["x"])
# y = collect(data["y"])

# # Удалим последний элемент если список переполнился
# pushfirst!(all_runs, y)
# if length(all_runs) > 5 pop!(all_runs); end;

# # Анализ последнего переходного процесса
# if length(all_runs) > 0
#     last_run = all_runs[1]
#     time_data = last_run.time
#     value_data = last_run.value
    
#     # Определяем установившееся значение (последние 10% данных)
#     steady_state_idx = Int.(
#         collect(
#             (round(0.9 * length(value_data)):length(value_data))
#         )
#     )
#     steady_state_value = mean(value_data[steady_state_idx])
    
#     # Определяем начальное значение
#     initial_value = value_data[1]
    
#     # Целевое значение (берем из задания)
#     target_value = x.value[end]  # предполагая, что x - это задание
    
#     # Находим максимальное отклонение (перерегулирование)
#     max_overshoot = maximum(value_data)
#     overshoot_percentage = abs((max_overshoot - steady_state_value) / (target_value - initial_value)) * 100
    
#     # Время установления (5%)
#     tolerance = 0.05 * abs(target_value - initial_value)
#     settling_time = nothing
    
#     for i in length(value_data):-1:1
#         if abs(value_data[i] - steady_state_value) > tolerance
#             settling_time = time_data[i]
#             break
#         end
#     end
    
#     # Время нарастания (10%-90%)
#     rise_time_10 = nothing
#     rise_time_90 = nothing
    
#     threshold_10 = initial_value + 
#         0.1 * (steady_state_value - initial_value)
    
#     threshold_90 = initial_value + 
#         0.9 * (steady_state_value - initial_value)
    
#     for i in 1:length(value_data)
#         if value_data[i] >= threshold_10 && rise_time_10 === nothing
#             rise_time_10 = time_data[i]
#         end
#         if value_data[i] >= threshold_90 && rise_time_90 === nothing
#             rise_time_90 = time_data[i]
#             break
#         end
#     end
    
#     rise_time = rise_time_90 - rise_time_10
    
#     # Выводим результаты анализа
#     println("═"^50)
#     println("АНАЛИЗ ПЕРЕХОДНОГО ПРОЦЕССА")
#     println("═"^50)
#     println("Установившееся значение: $(round(steady_state_value, digits=3))")
#     println("Перерегулирование: $(round(overshoot_percentage, digits=1))%")
    
#     if settling_time !== nothing
#         println("Время установления (5%): $(round(settling_time, digits=2)) с")
#     else
#         println("Время установления: процесс не установился")
#     end
    
#     if rise_time !== nothing && rise_time_10 !== nothing
#         println("Время нарастания (10%-90%): $(round(rise_time, digits=2)) с")
#     end
    
#     # Статическая ошибка (если есть)
#     static_error = abs(target_value - steady_state_value)
#     if static_error > 1e-6
#         println("Статическая ошибка: $(round(static_error, digits=4))")
#     else
#         println("Статическая ошибка: отсутствует")
#     end
    
#     # Количество колебаний
#     peaks = 0
#     for i in 2:length(value_data)-1
#         if value_data[i] > value_data[i-1] && value_data[i] > value_data[i+1] && 
#            value_data[i] > steady_state_value
#             peaks += 1
#         end
#     end
#     println("Количество колебаний: $peaks")
    
#     println("═"^50)
# end

# # Выведем графики
# gr()
# colors = [1, "skyblue", "lightblue", "powderblue", "lightblue1"];

# plot(x.time, x.value, c=:red, lw=1, size=(800,300), leg=false)
# for i in length(all_runs):-1:1
#     plot!(all_runs[i].time, all_runs[i].value, c=colors[i], lw=3)
# end
# plot!()