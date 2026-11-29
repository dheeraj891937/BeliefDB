(define (problem cs3)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    s p q - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (sealed s)
    (ontable p t1)
    (on s p)
    (clear s)
    (ontable q t2)
    (clear q)
  )
  (:goal (and
    (ontable s t1)
    (ontable q t1)
  ))
)
