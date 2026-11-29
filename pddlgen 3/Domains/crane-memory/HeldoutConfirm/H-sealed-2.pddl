(define (problem cs2)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 - table
    s p q - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (sealed s)
    (ontable s t1)
    (ontable p t1)
    (ontable q t1)
    (clear s)
    (clear p)
    (clear q)
  )
  (:goal (and
    (on p s)
  ))
)
