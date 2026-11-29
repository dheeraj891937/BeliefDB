(define (problem hs3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    s b - block
  )
  (:init
    (handempty c1)
    (ontable b t1)
    (on s b)
    (clear s)
    (sealed s)
  )
  (:goal (and
    (ontable s t1)
  ))
)
