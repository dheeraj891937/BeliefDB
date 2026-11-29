(define (problem cm1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 t3 - table
    m p q r - block
  )
  (:init
    (handempty c1)
    (marked m)
    (ontable m t3)
    (clear m)
    (ontable p t1)
    (ontable q t1)
    (clear p)
    (clear q)
    (ontable r t2)
    (clear r)
  )
  (:goal (and
    (on r m)
  ))
)
