(define (problem hs2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    s b - block
  )
  (:init
    (handempty c1)
    (ontable s t1)
    (ontable b t1)
    (clear s)
    (clear b)
    (sealed s)
  )
  (:goal (and
    (on b s)
  ))
)
