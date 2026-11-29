(define (problem p14)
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
    (on plate sink1)
    (closed fridge1)
    (clear sink1)
    (clear counter1)
    (clear table1)
  )

  (:goal
    (clean stove1)
  )
)
