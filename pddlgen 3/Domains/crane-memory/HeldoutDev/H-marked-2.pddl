(define (problem dm2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    m x y - block
  )
  (:init
    (handempty c1)
    (marked m)
    (ontable m t1)
    (ontable x t1)
    (clear m)
    (clear x)
    (ontable y t2)
    (clear y)
  )
  (:goal (and
    (on m y)
  ))
)
