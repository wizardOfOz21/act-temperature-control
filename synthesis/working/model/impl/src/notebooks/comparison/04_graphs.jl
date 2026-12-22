using Plots
function show_curves(names)
    p = plot(xlabel="Время, с",ylabel="Температура, °C",legend=:bottomright)
    hspan!(p,[58.0,62.0],alpha=0.12,label="Полоса допуска")
    hline!(p,[T_nom],color=:black,linestyle=:dash,label="Уставка")
    for name in names
        a = runs[name]
        plot!(p,a.t,a.y,label=name,linewidth=2)
    end
    display(p)
end
show_curves(["p","pi","pi2","manual"])
show_curves(["zn","adjusted"])
show_curves(["manual","adjusted","auto","unrestricted"])

losses = last.(trials)
progress_plot = scatter(eachindex(losses),losses,xlabel="Номер расчёта",ylabel="J",
                        label="Значение в проверенной точке",markersize=3)
plot!(progress_plot,accumulate(min,losses),seriestype=:steppost,linewidth=2,label="Лучшее значение")
vline!(progress_plot,[8.5],linestyle=:dash,label="Начало последовательного подбора")
display(progress_plot)
