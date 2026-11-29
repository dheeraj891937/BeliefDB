(define (problem hm2)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    m b - block
  )
  (:init
    (handempty c1)
    (ontable m t1)
    (ontable b t1)
    (clear m)
    (clear b)
    (marked m)
  )
  (:goal (and
    (on m b)
  ))
)
