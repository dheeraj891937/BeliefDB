(define (problem p02)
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
    (on tomato counter1)
    (on plate sink1)
    (closed fridge1)
    (clear counter1)
    (clear sink1)
    (clear table1)
  )

  (:goal
        (and
      (cooked tomato)
      (in tomato fridge1)
    )
  )
)
