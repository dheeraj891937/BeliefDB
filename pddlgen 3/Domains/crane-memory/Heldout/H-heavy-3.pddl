(define (problem hh3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    h a - block
  )
  (:init
    (handempty c1)
    (heavy-capable c1)
    (heavy h)
    (ontable h t1)
    (ontable a t1)
    (clear h)
    (clear a)
  )
  (:goal (and
    (on a h)
  ))
)
