(define (problem p01)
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
    (on tomato counter1)
    (on plate sink1)
    (on apple prep1)
    (closed fridge1)
    (closed cabinet1)
    (clear counter1)
    (clear sink1)
    (clear prep1)
    (clear table1)
  )

  (:goal
        (and
      (cooked tomato)
      (clean plate)
      (in tomato fridge1)
    )
  )
)
