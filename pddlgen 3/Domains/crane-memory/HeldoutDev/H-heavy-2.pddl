(define (problem dh2)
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
    (ontable x t1)
    (clear h)
    (clear x)
    (ontable y t2)
    (clear y)
  )
  (:goal (and
    (ontable h t2)
  ))
)
