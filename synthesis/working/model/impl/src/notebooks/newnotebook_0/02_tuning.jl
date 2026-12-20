# Выполнить эту ячейка для начала ннтерактивной настройки
# PID-регулятора (пердставленного в форме Parallel)

StopTime = 769 # @param {type:"slider",min:0,max:1000,step:1}

Kp_max = 100.0 # @param {type:"number",placeholder:"1.0"}
Ki_max = 10.0  # @param {type:"number",placeholder:"1.0"}
Kd_max = 100.0 # @param {type:"number",placeholder:"1.0"}

P = 0.3 # @param {type:"slider",min:0,max:1,step:0.01}
I = 0.1 # @param {type:"slider",min:0,max:1,step:0.01}
D = 0.63 # @param {type:"slider",min:0,max:1,step:0.01}

N = 3.47 # @param {type:"slider", min:0,max:10,step:0.01}
# τ_f = 1/N  #, с --- постоянная времени фильтра дифференциатора

engee.set_param!(
    "pid_manual_tuning/PID-controller", 
    "P"=>P*Kp_max, 
    "I"=>I*Ki_max, 
    "D"=>D*Kd_max,
    "N"=>N
)

engee.set_param!("pid_manual_tuning", "StopTime"=>StopTime)

# Запустить модель и получим результаты
data = engee.run("pid_manual_tuning"; verbose=true)

x = collect(data["T_nom(t)"])

y = collect(data["T(t)"])


# using Plots

# Сохраняем текущий опыт для сравнения с предыдущими
pushfirst!(all_runs, copy(y))
if length(all_runs) > 5
    pop!(all_runs)
end

# Данные текущего опыта
time_data = y.time
value_data = y.value

target_value = x.value[end]
initial_value = value_data[1]
final_value = value_data[end]

println("═"^50)
println("АНАЛИЗ ПЕРЕХОДНОГО ПРОЦЕССА")
println("═"^50)
println("Заданная температура: $(round(target_value, digits=3)) °C")
println("Начальная температура: $(round(initial_value, digits=3)) °C")
println("Температура в конце моделирования: $(round(final_value, digits=3)) °C")
println("Ошибка в конце моделирования: $(round(target_value - final_value, digits=3)) °C")

change = target_value - initial_value

if !iszero(change)
    direction = sign(change)
    amplitude = abs(change)

    # Перерегулирование относительно заданной температуры
    overshoot = max(
        0.0,
        maximum(direction .* (value_data .- target_value)) / amplitude
    ) * 100

    println("Перерегулирование: $(round(overshoot, digits=1))%")

    # Время нарастания: от 10% до 90% заданного изменения температуры
    idx_10 = findfirst(
        value -> direction * (value - initial_value) >= 0.1 * amplitude,
        value_data
    )
    idx_90 = findfirst(
        value -> direction * (value - initial_value) >= 0.9 * amplitude,
        value_data
    )

    if idx_10 !== nothing && idx_90 !== nothing
        rise_time = time_data[idx_90] - time_data[idx_10]
        println("Время нарастания 10–90%: $(round(rise_time, digits=2)) с")
    else
        println("Время нарастания 10–90%: порог 90% не достигнут")
    end

    # Последний выход за полосу ±5% от заданной температуры
    tolerance = 0.05 * amplitude
    last_outside = findlast(
        value -> abs(value - target_value) > tolerance,
        value_data
    )

    if last_outside === nothing
        println("Температура находилась в полосе ±5% всю запись")
    elseif last_outside == length(value_data)
        println("К концу моделирования температура не удержалась в полосе ±5%")
    else
        settling_time = time_data[last_outside + 1]
        println(
            "С $(round(settling_time, digits=2)) с температура остаётся " *
            "в полосе ±5% до конца записи"
        )
    end
else
    println("Времена нарастания и перерегулирование не определяются: " *
            "задание равно начальной температуре")
end

println("═"^50)

# График задания и последних пяти опытов
colors = [:blue, :skyblue, :steelblue, :lightblue, :gray]

p = plot(
    x.time, x.value;
    color = :red,
    linewidth = 2,
    label = "Заданная температура",
    xlabel = "Время, с",
    ylabel = "Температура, °C",
    size = (800, 400)
)

# Старые опыты рисуем первыми, последний — поверх них
for i in length(all_runs):-1:1
    plot!(
        p,
        all_runs[i].time,
        all_runs[i].value;
        color = colors[i],
        linewidth = i == 1 ? 3 : 1.5,
        label = i == 1 ? "Текущий опыт" : "Предыдущий опыт $(i - 1)"
    )
end

display(p)


