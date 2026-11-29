(define (problem p04)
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
    (on apple counter1)
    (on plate sink1)
    (closed fridge1)
    (clear counter1)
    (clear sink1)
    (clear table1)
  )

  (:goal
    (and (sliced apple) (clean plate))
  )
)
