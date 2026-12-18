% ============================================================
% Проект: учёт нарушений ПДД
% Загрузка:  ?- [violations].
% Запросы:   ?- violations_by_type(превышение_скорости).
%            ?- count_violations('А123ВС77', N).
%            ?- cars_with_violations.
%            ?- has_unpaid_fine('А123ВС77').
%            ?- show_all.
% ============================================================


% --- ФАКТЫ: violation(Автомобиль, Тип, Время, Штраф_оплачен[да|нет]) ---
violation('А123ВС77', превышение_скорости,  '08:40', нет).
violation('А123ВС77', красный_свет,         '13:05', да).
violation('В456ОР16', неправильная_парковка,'09:12', нет).
violation('К789МН16', превышение_скорости,  '17:55', нет).
violation('К789МН16', красный_свет,         '18:20', нет).
violation('М321СТ77', неправильная_парковка,'11:47', да).


% 1. Вывод всех нарушений заданного типа.
% fail заставляет перебрать ВСЕ подходящие факты ("fail-цикл"),
% второе правило нужно, чтобы запрос завершился успехом
violations_by_type(Type) :-
    violation(Car, Type, Time, Paid),
    format('Автомобиль: ~w | время: ~w | штраф оплачен: ~w~n',
           [Car, Time, Paid]),
    fail.
violations_by_type(_).


% 2. Подсчёт нарушений автомобиля.
% findall(шаблон, цель, список) — собирает ВСЕ решения цели в список
count_violations(Car, Count) :-
    findall(Type-Time, violation(Car, Type, Time, _), List),
    length(List, Count).


% 3. Все автомобили, у которых есть нарушения.
% setof — как findall, но без дубликатов и с сортировкой;
% T^Time^P^ — "существуют T, Time, P" (их значения в список не берём)
cars_with_violations :-
    setof(Car, T^Time^P^violation(Car, T, Time, P), Cars),
    forall(member(C, Cars),
           format('Есть нарушения: ~w~n', [C])).


% 4. Есть ли у автомобиля неоплаченный штраф
has_unpaid_fine(Car) :-
    violation(Car, _, _, нет).


% 5. Вывод всех нарушений в системе
show_all :-
    forall(violation(Car, Type, Time, Paid),
           format('~w | ~w | ~w | оплачен: ~w~n',
                  [Car, Type, Time, Paid])).
