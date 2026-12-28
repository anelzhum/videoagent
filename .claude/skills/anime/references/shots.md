# Ракурсы, переходы, графика

(П) - проверено в «Мотыльке» и сработало. (О) - обычный приём аниме, у нас ещё не проверялся, сначала дешёвая проба.
Английские фразы вставлять в план промпта. В каждом плане: крупность + откуда камера + одно действие + что с лицом + что делает камера.

## Ракурсы
| для чего | как написать |
|---|---|
| сила, решимость (П) | `extreme low angle from behind the ball, the ball huge in the foreground, he stands with legs wide apart` |
| усталость, тяжесть (П) | `medium shot from low angle, he walks slowly towards us, shoulders heavy, steam of breath` |
| одиночество (П) | `wide shot from behind, a tiny figure under the huge dark stadium` |
| перелом внутри героя (П) | `extreme close-up of his eyes looking down, the eyes snap up to us, one gold glint in the iris` |
| нежность, слёзы (П) | `front three-quarter close-up, lips tremble, a single tear`, камера медленно ближе |
| удар по мячу (П) | `side view with exaggerated perspective, body arched like a bow, one single smear drawing` |
| вставка-деталь 0,8-1,5 с (П) | `insert, ground level: the boot stamps into wet grass, drawn water splashes up` |
| прощание, благодарность (П) | `low angle medium close-up, he lifts his face, points one finger to the sky` |
| чувства без слов (О) | `insert of hands: fingers tremble, she presses the diary to her chest` |
| вратарь, прыжок (О) | `body stretched across the whole frame, glove toward the camera, strong perspective` |
| расстояние между людьми (О) | `both seen through wet glass, shadows of raindrops run down the face` |

Чередовать: общий - крупный - деталь. Два одинаковых плана подряд не ставить. Лицо держать в верхних двух третях: внизу субтитры.
Самый долгий план - на чувство (3-4,5 с), самые короткие - на удар.

## Переходы
| переход | когда | как |
|---|---|---|
| жёсткая склейка (П) | почти всегда | `hard cuts`; монтажные «шторки» и вращения не ставить |
| белая вспышка (П) | в воспоминание, стык двух сцен | сцена кончается `the white light fills the whole frame`, следующая начинается со света |
| уход в белое ~2 с (П) | конец истории | `slow fade to white`, растянуть на монтаже |
| та же поза в другом месте (О) | «прошёл год» | `match cut: exactly the same side view, same pose, same size and place in the frame` |
| тишина перед ударом (П) | главный миг | звук пропадает на 0,5-2 с, потом удар; картинка меняется вместе со звуком |
| звук раньше картинки (О) | мягко войти в новое место | волны или голос начинаются за 0,3-0,5 с до склейки |

## Графика
- **Кадры-вспышки (П)**, только в миг удара, по 2-4 кадра: белый рисунок на чёрном → грубая чёрная тушь на белом → золотые лучи → белый.
  `impact frames, each only a few frames: white line drawing on black; rough black ink drawing on white; full white`.
- **Линии скорости (П):** вместо фона, только на пике: `background replaced by black and white speed lines`.
- **Смазанный рисунок (П):** быстрый взмах одним рисунком: `one single smear drawing`.
- **Свет (П):** половина лица в плоской тени, тонкая светлая линия по краю фигуры, фон написан кистью. Холодное настоящее, тёплая память.
- **Погода (П):** дождь, пар изо рта, ветер в волосах, капли замирают в воздухе.
- **Нельзя (проверено, выглядит дёшево):** ауры, золотые шлейфы, блёстки, молнии вокруг тела, блики и лучи, светящиеся глаза, камера кругами вокруг героя,
  замедленная съёмка, плавная «съёмка», 3D.
- **Текст в кадре не просить у модели:** выходят каракули. Надписи, дневник, счёт рисовать на монтаже.
- Субтитры и белые экраны - раздел «Монтаж» в `SKILL.md`.

## Движение
Спокойная сцена: рисунок держится, двигаются рот, веки, волосы, работает камера (П). Живая или любовная сцена: каждое движение как
пружина - чуть назад, резкий рывок, волосы долетают позже (О, `romance.md`). Одной неподвижности мало: сцену с замершими позами
владелица навыка забраковала («недостаточно движений»). Поэтому движение проверять **пробой на 4 секунды** до полной сцены.
