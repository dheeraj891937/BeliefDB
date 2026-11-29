(define (problem dm1)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    m x y - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (marked m)
    (ontable m t2)
    (ontable y t2)
    (clear m)
    (clear y)
    (ontable x t1)
    (clear x)
  )
  (:goal (and
    (on x m)
  ))
)
