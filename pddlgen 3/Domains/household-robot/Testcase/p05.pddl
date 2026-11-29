(define (problem p05)
  (:domain household-robot-test)

  (:objects
    table1 counter1 sink1 prep1 - surface
    fridge1 cabinet1 - container
    stove1 microwave1 - appliance
    knife - utensil
    tomato apple - food
    plate cup bowl - smallobjects
  )

  (:init
    (handempty)
    (on knife table1)
    (on apple counter1)
    (on bowl sink1)
    (closed cabinet1)
    (clear counter1)
    (clear sink1)
    (clear prep1)
    (clear table1)
  )

  (:goal
        (and
      (cooked apple)
      (clean bowl)
      (not (powered-on stove1))
    )
  )
)
