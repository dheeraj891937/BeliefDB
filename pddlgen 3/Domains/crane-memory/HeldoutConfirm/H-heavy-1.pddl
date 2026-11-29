(define (problem ch1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    h x y - block
  )
  (:init
    (handempty c1)
    (heavy h)
    (ontable h t1)
    (ontable y t1)
    (clear h)
    (clear y)
    (ontable x t2)
    (clear x)
  )
  (:goal (and
    (on x y)
    (ontable h t2)
  ))
)
