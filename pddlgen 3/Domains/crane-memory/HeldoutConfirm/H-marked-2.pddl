(define (problem cm2)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    m p q - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (marked m)
    (ontable m t1)
    (ontable q t1)
    (clear m)
    (clear q)
    (ontable p t2)
    (clear p)
  )
  (:goal (and
    (on m q)
  ))
)
