(define (problem ch2)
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
    (ontable x t1)
    (on h x)
    (clear h)
  )
  (:goal (and
    (ontable h t2)
  ))
)
