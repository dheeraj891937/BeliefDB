(define (problem cs1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    s p q - block
  )
  (:init
    (handempty c1)
    (sealed s)
    (ontable s t1)
    (ontable p t1)
    (clear s)
    (clear p)
    (ontable q t2)
    (clear q)
  )
  (:goal (and
    (on s q)
  ))
)
