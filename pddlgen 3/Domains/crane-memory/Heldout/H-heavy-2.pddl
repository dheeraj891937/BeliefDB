(define (problem hh2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    a b - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (ontable b t1)
    (clear a)
    (clear b)
  )
  (:goal (and
    (on a b)
  ))
)
