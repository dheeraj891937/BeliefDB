(define (problem p11)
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
    (on cup sink1)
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
      (in tomato fridge1)
      (clean cup)
      (in cup cabinet1)
      (closed fridge1)
      (closed cabinet1)
    )
  )
)
