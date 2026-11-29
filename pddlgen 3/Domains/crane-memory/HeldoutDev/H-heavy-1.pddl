(define (problem dh1)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    h x - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (heavy h)
    (ontable h t1)
    (clear h)
    (ontable x t2)
    (clear x)
  )
  (:goal (and
    (on h x)
  ))
)
